import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

from alessa.database import connect, initialize
from alessa.domain.catalog import (
    CustomerDetails,
    DuplicateProductNameError,
    InventoryMovement,
    OpeningStock,
    Product,
    ProductDetails,
)
from alessa.domain.dates import audit_timestamp, business_today


class Catalog:
    """Store products, customers and opening stock in SQLite."""

    def __init__(self, path: Path, clock: Callable[[], datetime] | None = None) -> None:
        self._path = path
        self._clock = clock or (lambda: datetime.now(UTC))
        initialize(path)

    def add_product(self, details: ProductDetails, opening: OpeningStock | None = None) -> str:
        product_id = str(uuid4())
        now = audit_timestamp(self._clock())
        recorded_at = now.isoformat()
        with closing(connect(self._path)) as connection, connection:
            try:
                connection.execute(
                    """
                    INSERT INTO product (id, name, name_key, cash_minor, installments_minor, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        product_id,
                        details.name,
                        details.name_key,
                        details.cash_minor,
                        details.installments_minor,
                        recorded_at,
                        recorded_at,
                    ),
                )
            except sqlite3.IntegrityError as error:
                self._raise_duplicate(error)
                raise
            if opening is not None:
                stocked_on = business_today(lambda: now).isoformat()
                lot_id = str(uuid4())
                connection.execute(
                    """
                    INSERT INTO inventory_lot
                        (id, product_id, stocked_on, recorded_at, quantity_received, unit_cost_minor)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (lot_id, product_id, stocked_on, recorded_at, opening.quantity, opening.unit_cost_minor),
                )
                connection.execute(
                    """
                    INSERT INTO inventory_movement
                        (id, product_id, lot_id, kind, quantity_delta, occurred_on, recorded_at)
                    VALUES (?, ?, ?, 'opening', ?, ?, ?)
                    """,
                    (str(uuid4()), product_id, lot_id, opening.quantity, stocked_on, recorded_at),
                )
        return product_id

    def edit_product(self, product_id: str, details: ProductDetails) -> None:
        with closing(connect(self._path)) as connection, connection:
            try:
                result = connection.execute(
                    """
                    UPDATE product
                    SET name = ?, name_key = ?, cash_minor = ?, installments_minor = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        details.name,
                        details.name_key,
                        details.cash_minor,
                        details.installments_minor,
                        audit_timestamp(self._clock()).isoformat(),
                        product_id,
                    ),
                )
            except sqlite3.IntegrityError as error:
                self._raise_duplicate(error)
                raise
            if not result.rowcount:
                raise ValueError("El producto ya no está disponible.")

    @staticmethod
    def _raise_duplicate(error: sqlite3.IntegrityError) -> None:
        if error.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
            raise DuplicateProductNameError("Ya existe un producto con ese nombre.") from error

    def products(self) -> list[Product]:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            rows = connection.execute("SELECT * FROM product ORDER BY name_key, id").fetchall()
            stock: dict[str, int] = {}
            for movement in connection.execute("SELECT product_id, quantity_delta FROM inventory_movement"):
                product_id = movement["product_id"]
                stock[product_id] = stock.get(product_id, 0) + movement["quantity_delta"]
        return [
            Product(
                row["id"],
                ProductDetails(row["name"], row["cash_minor"], row["installments_minor"]),
                stock.get(row["id"], 0),
            )
            for row in rows
        ]

    def movements(self, product_id: str) -> list[InventoryMovement]:
        with closing(connect(self._path)) as connection:
            rows = connection.execute(
                """
                SELECT COALESCE(e.kind, CASE WHEN r.cancelled_sale_id IS NOT NULL
                                            THEN 'sale_cancellation' ELSE m.kind END) AS kind,
                       m.quantity_delta, m.occurred_on FROM inventory_movement AS m
                LEFT JOIN inventory_movement_reversal AS r ON r.movement_id = m.id
                LEFT JOIN purchase_event AS e ON e.id = r.purchase_event_id
                WHERE m.product_id = ? ORDER BY m.occurred_on DESC, m.recorded_at DESC, m.rowid DESC
                """,
                (product_id,),
            ).fetchall()
        return [
            InventoryMovement(row["kind"], row["quantity_delta"], date.fromisoformat(row["occurred_on"]))
            for row in rows
        ]

    def add_customer(self, details: CustomerDetails) -> str:
        customer_id = str(uuid4())
        now = audit_timestamp(self._clock()).isoformat()
        with closing(connect(self._path)) as connection, connection:
            connection.execute(
                "INSERT INTO customer (id, name, phone, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (customer_id, details.name, details.phone, now, now),
            )
        return customer_id

    def customers(self) -> list[CustomerDetails]:
        return [CustomerDetails(row["name"], row["phone"]) for row in self._customer_rows()]

    def customer_choices(self) -> list[tuple[str, CustomerDetails]]:
        return [(row["id"], CustomerDetails(row["name"], row["phone"])) for row in self._customer_rows()]

    def _customer_rows(self) -> list[sqlite3.Row]:
        with closing(connect(self._path)) as connection:
            return connection.execute("SELECT id, name, phone FROM customer ORDER BY name, id").fetchall()
