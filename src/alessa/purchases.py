import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

from alessa.database import connect, initialize
from alessa.domain.catalog import SQLITE_MAX_INTEGER
from alessa.domain.dates import audit_timestamp, business_today
from alessa.domain.purchases import Expense, PurchaseDates, PurchaseLine


@dataclass(frozen=True, slots=True)
class StoredPurchaseLine:
    id: str
    product_name: str
    details: PurchaseLine


@dataclass(frozen=True, slots=True)
class StoredPurchase:
    id: str
    created_on: date
    dates: PurchaseDates | None
    lines: tuple[StoredPurchaseLine, ...]


class Purchases:
    def __init__(self, path: Path, clock: Callable[[], datetime] | None = None) -> None:
        self._path = path
        self._clock = clock or (lambda: datetime.now(UTC))
        initialize(path)

    def today(self) -> date:
        return business_today(self._clock)

    def add_purchase(
        self, key: str, dates: PurchaseDates, lines: Sequence[PurchaseLine], shipping_minor: int = 0
    ) -> str:
        def save(connection: sqlite3.Connection, now: datetime) -> str:
            if not lines:
                raise ValueError("Agrega al menos un producto a la compra.")
            purchase_id = str(uuid4())
            timestamp = now.isoformat()
            connection.execute(
                """
                INSERT INTO purchase (id, created_on, received_on, paid_on, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'paid', ?, ?)
                """,
                (
                    purchase_id,
                    business_today(lambda: now).isoformat(),
                    dates.received_on.isoformat(),
                    dates.paid_on.isoformat(),
                    timestamp,
                    timestamp,
                ),
            )
            for line in lines:
                line_id = str(uuid4())
                connection.execute(
                    """
                    INSERT INTO purchase_line (id, purchase_id, product_id, quantity, unit_cost_minor)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (line_id, purchase_id, line.product_id, line.quantity, line.unit_cost_minor),
                )
                self._receive(connection, line_id, line, dates.received_on, timestamp)
            self._shipping(connection, purchase_id, dates, shipping_minor)
            return purchase_id

        return self._perform(key, "purchase", save)

    def confirm_purchase(
        self, key: str, purchase_id: str, dates: PurchaseDates, costs: dict[str, int], shipping_minor: int = 0
    ) -> str:
        def save(connection: sqlite3.Connection, now: datetime) -> str:
            timestamp = now.isoformat()
            updated = connection.execute(
                """
                UPDATE purchase SET status = 'paid', received_on = ?, paid_on = ?, updated_at = ?
                WHERE id = ? AND status = 'pending_confirmation'
                """,
                (dates.received_on.isoformat(), dates.paid_on.isoformat(), timestamp, purchase_id),
            )
            if not updated.rowcount:
                raise ValueError("Esta compra ya no está por confirmar.")
            lines = self._lines(connection, purchase_id)
            if not lines or costs.keys() != {line.id for line in lines}:
                raise ValueError("Confirma el costo de cada partida.")
            for line in lines:
                confirmed = PurchaseLine(line.details.product_id, line.details.quantity, costs[line.id])
                connection.execute(
                    "UPDATE purchase_line SET unit_cost_minor = ? WHERE id = ?", (confirmed.unit_cost_minor, line.id)
                )
                self._receive(connection, line.id, confirmed, dates.received_on, timestamp)
            self._shipping(connection, purchase_id, dates, shipping_minor)
            return purchase_id

        return self._perform(key, f"confirm_purchase:{purchase_id}", save)

    def add_expense(self, key: str, expense: Expense) -> str:
        return self._perform(key, "expense", lambda connection, _now: self._insert_expense(connection, expense))

    def purchases(self) -> list[StoredPurchase]:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            rows = connection.execute(
                """
                SELECT * FROM purchase
                ORDER BY status DESC, COALESCE(received_on, created_on) DESC, created_at DESC, id
                """
            ).fetchall()
            return [
                StoredPurchase(
                    row["id"],
                    date.fromisoformat(row["created_on"]),
                    PurchaseDates(date.fromisoformat(row["received_on"]), date.fromisoformat(row["paid_on"]))
                    if row["status"] == "paid"
                    else None,
                    self._lines(connection, row["id"]),
                )
                for row in rows
            ]

    def expenses(self) -> list[Expense]:
        with closing(connect(self._path)) as connection:
            rows = connection.execute("SELECT * FROM expense ORDER BY paid_on DESC, id").fetchall()
        return [
            Expense(
                row["name"],
                row["amount_minor"],
                date.fromisoformat(row["incurred_on"]),
                date.fromisoformat(row["paid_on"]),
                bool(row["is_shipping"]),
                row["purchase_id"],
            )
            for row in rows
        ]

    def _perform(self, key: str, kind: str, save: Callable[[sqlite3.Connection, datetime], str]) -> str:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            receipt = connection.execute(
                "SELECT kind, result_id FROM operation_receipt WHERE id = ?", (key,)
            ).fetchone()
            if receipt is not None:
                if receipt["kind"] != kind:
                    raise ValueError("Esta operación ya se usó para otro registro.")
                return str(receipt["result_id"])
            result = save(connection, audit_timestamp(self._clock()))
            connection.execute("INSERT INTO operation_receipt VALUES (?, ?, ?)", (key, kind, result))
        return result

    @staticmethod
    def _lines(connection: sqlite3.Connection, purchase_id: str) -> tuple[StoredPurchaseLine, ...]:
        rows = connection.execute(
            """
            SELECT pl.*, p.name FROM purchase_line AS pl JOIN product AS p ON p.id = pl.product_id
            WHERE pl.purchase_id = ? ORDER BY pl.rowid
            """,
            (purchase_id,),
        )
        return tuple(
            StoredPurchaseLine(
                row["id"], row["name"], PurchaseLine(row["product_id"], row["quantity"], row["unit_cost_minor"])
            )
            for row in rows
        )

    @staticmethod
    def _receive(
        connection: sqlite3.Connection, line_id: str, line: PurchaseLine, received_on: date, timestamp: str
    ) -> None:
        stock = connection.execute(
            "SELECT COALESCE(SUM(quantity_delta), 0) FROM inventory_movement WHERE product_id = ?", (line.product_id,)
        ).fetchone()[0]
        if stock + line.quantity > SQLITE_MAX_INTEGER:
            raise ValueError("La cantidad recibida supera el límite de existencias del producto.")
        applied_to_shortage = min(line.quantity, max(0, -stock))
        lot_id = str(uuid4())
        connection.execute(
            """
            INSERT INTO inventory_lot (id, product_id, purchase_line_id, stocked_on, recorded_at,
                                       quantity_received, quantity_applied_to_shortage, unit_cost_minor)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lot_id,
                line.product_id,
                line_id,
                received_on.isoformat(),
                timestamp,
                line.quantity,
                applied_to_shortage,
                line.unit_cost_minor,
            ),
        )
        connection.execute(
            """
            INSERT INTO inventory_movement (id, product_id, lot_id, kind, quantity_delta, occurred_on, recorded_at)
            VALUES (?, ?, ?, 'purchase', ?, ?, ?)
            """,
            (str(uuid4()), line.product_id, lot_id, line.quantity, received_on.isoformat(), timestamp),
        )

    def _shipping(
        self, connection: sqlite3.Connection, purchase_id: str, dates: PurchaseDates, amount_minor: int
    ) -> None:
        shipping = Expense("Envío", amount_minor, dates.received_on, dates.paid_on, True, purchase_id)
        if shipping.amount_minor:
            self._insert_expense(connection, shipping)

    @staticmethod
    def _insert_expense(connection: sqlite3.Connection, expense: Expense) -> str:
        if expense.purchase_id is not None:
            purchase = connection.execute("SELECT status FROM purchase WHERE id = ?", (expense.purchase_id,)).fetchone()
            if purchase is None or purchase["status"] != "paid":
                raise ValueError("Vincula el envío a una compra pagada.")
        expense_id = str(uuid4())
        connection.execute(
            """
            INSERT INTO expense (id, name, amount_minor, incurred_on, paid_on, is_shipping, purchase_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                expense_id,
                expense.name,
                expense.amount_minor,
                expense.incurred_on.isoformat(),
                expense.paid_on.isoformat(),
                int(expense.is_shipping),
                expense.purchase_id,
            ),
        )
        return expense_id
