import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from alessa.database import connect, initialize, record_operation
from alessa.domain.catalog import SQLITE_MAX_INTEGER
from alessa.domain.dates import audit_timestamp, business_today
from alessa.domain.purchases import Expense, PurchaseDates, PurchaseLine
from alessa.inventory import (
    lot_remainders,
    record_shortage_use,
    registered_stock,
    reverse_movements,
    stock_reservations,
)


@dataclass(frozen=True, slots=True)
class StoredPurchaseLine:
    id: str
    product_name: str
    details: PurchaseLine
    prior_unit_cost_minor: int | None
    pending_quantity: int | None


@dataclass(frozen=True, slots=True)
class PurchaseEvent:
    kind: Literal["cancel", "restore"]
    on: date
    reason: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class PurchaseCostCandidate:
    lot_id: str
    received_on: date
    unit_cost_minor: int
    quantity_to_link: int


@dataclass(frozen=True, slots=True)
class StoredPurchase:
    id: str
    created_on: date
    dates: PurchaseDates | None
    lines: tuple[StoredPurchaseLine, ...]
    events: tuple[PurchaseEvent, ...]
    source_cancelled: bool
    dependency: str | None

    @property
    def cancelled(self) -> bool:
        return bool(self.events and self.events[-1].kind == "cancel")

    @property
    def can_confirm(self) -> bool:
        return (
            self.dates is None
            and not self.cancelled
            and not self.source_cancelled
            and all(line.pending_quantity in (None, line.details.quantity) for line in self.lines)
        )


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
            record_shortage_use(connection, {line.product_id for line in lines}, timestamp)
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
                  AND NOT EXISTS (SELECT 1 FROM cancelled_purchase AS cp WHERE cp.purchase_id = purchase.id)
                  AND NOT EXISTS (SELECT 1 FROM sale_cancellation AS sc WHERE sc.sale_id = purchase.source_sale_id)
                  AND NOT EXISTS (
                      SELECT 1 FROM purchase_line AS l JOIN effective_sale_cost AS a ON a.provisional_line_id = l.id
                      WHERE l.purchase_id = purchase.id AND a.lot_id IS NOT NULL
                  )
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
                lot_id = self._receive(connection, line.id, confirmed, dates.received_on, timestamp)
                connection.execute(
                    """
                    INSERT INTO sale_cost_revision (allocation_id, lot_id, quantity, created_at)
                    SELECT a.id, ?, a.quantity, ? FROM effective_sale_cost AS a JOIN sale AS s ON s.id = a.sale_id
                    WHERE a.provisional_line_id = ? AND ? <= s.sold_on
                    """,
                    (lot_id, timestamp, line.id, dates.received_on.isoformat()),
                )
            self._shipping(connection, purchase_id, dates, shipping_minor)
            record_shortage_use(connection, {line.details.product_id for line in lines}, timestamp)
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
                    self._events(connection, row["id"]),
                    self._source_cancelled(connection, row["source_sale_id"]),
                    self._dependency(connection, row["id"]),
                )
                for row in rows
            ]

    def cost_candidates(self, allocation_id: str) -> tuple[PurchaseCostCandidate, ...]:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            return self._cost_candidates(connection, allocation_id)

    def link_cost(self, key: str, allocation_id: str, lot_id: str) -> str:
        def save(connection: sqlite3.Connection, now: datetime) -> str:
            candidate = next(
                (lot for lot in self._cost_candidates(connection, allocation_id) if lot.lot_id == lot_id), None
            )
            if candidate is None:
                raise ValueError("El lote ya no tiene unidades elegibles para vincular.")
            timestamp = now.isoformat()
            connection.execute(
                "INSERT INTO sale_cost_revision (allocation_id, lot_id, quantity, created_at) VALUES (?, ?, ?, ?)",
                (allocation_id, lot_id, candidate.quantity_to_link, timestamp),
            )
            product_id = connection.execute(
                "SELECT product_id FROM effective_sale_cost WHERE id = ?", (allocation_id,)
            ).fetchone()[0]
            record_shortage_use(connection, {product_id}, timestamp)
            return allocation_id

        return self._perform(key, f"link_cost:{allocation_id}", save)

    @staticmethod
    def _cost_candidates(connection: sqlite3.Connection, allocation_id: str) -> tuple[PurchaseCostCandidate, ...]:
        cost = connection.execute(
            """
            SELECT a.product_id, a.quantity, s.sold_on FROM effective_sale_cost AS a
            JOIN sale AS s ON s.id = a.sale_id
            WHERE a.id = ? AND a.lot_id IS NULL
              AND NOT EXISTS (SELECT 1 FROM sale_cancellation AS sc WHERE sc.sale_id = s.id)
            """,
            (allocation_id,),
        ).fetchone()
        if cost is None:
            return ()
        return tuple(
            PurchaseCostCandidate(
                lot["id"],
                date.fromisoformat(lot["stocked_on"]),
                lot["unit_cost_minor"],
                min(lot["remaining"], cost["quantity"]),
            )
            for lot in lot_remainders(connection, cost["product_id"])
            if lot["purchase_line_id"] and lot["stocked_on"] <= cost["sold_on"] and lot["remaining"] > 0
        )

    def cancel_purchase(
        self, key: str, purchase_id: str, on: date, reason: str, *, expected_paid: bool | None = None
    ) -> str:
        return self._change_status(key, purchase_id, on, reason, "cancel", expected_paid)

    def restore_purchase(
        self, key: str, purchase_id: str, on: date, reason: str, *, expected_paid: bool | None = None
    ) -> str:
        return self._change_status(key, purchase_id, on, reason, "restore", expected_paid)

    def _change_status(
        self,
        key: str,
        purchase_id: str,
        on: date,
        reason: str,
        kind: Literal["cancel", "restore"],
        expected_paid: bool | None,
    ) -> str:
        def save(connection: sqlite3.Connection, now: datetime) -> str:
            purchase = connection.execute("SELECT * FROM purchase WHERE id = ?", (purchase_id,)).fetchone()
            if purchase is None:
                raise ValueError("No se encontró la compra.")
            paid = purchase["status"] == "paid"
            if expected_paid is not None and expected_paid != paid:
                raise ValueError("La compra cambió de estado. Abre su ficha para revisar el importe.")
            events = self._events(connection, purchase_id)
            self._validate_status_change(connection, purchase, events, kind, on, reason)
            timestamp = now.isoformat()
            connection.execute(
                """INSERT INTO purchase_event (id, purchase_id, kind, occurred_on, paid, reason, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (key, purchase_id, kind, on.isoformat(), paid, reason.strip(), timestamp),
            )
            movements = connection.execute(
                """
                SELECT m.* FROM inventory_movement AS m JOIN inventory_lot AS l ON l.id = m.lot_id
                JOIN purchase_line AS pl ON pl.id = l.purchase_line_id
                WHERE m.kind = 'purchase' AND pl.purchase_id = ? ORDER BY m.rowid
                """,
                (purchase_id,),
            ).fetchall()
            products = reverse_movements(
                connection, movements, on, timestamp, purchase_event_id=key, restoring=kind == "restore"
            )
            record_shortage_use(connection, products, timestamp)
            return purchase_id

        return self._perform(key, f"{kind}_purchase:{purchase_id}", save)

    @classmethod
    def _validate_status_change(
        cls,
        connection: sqlite3.Connection,
        purchase: sqlite3.Row,
        events: tuple[PurchaseEvent, ...],
        kind: Literal["cancel", "restore"],
        on: date,
        reason: str,
    ) -> None:
        cancelled = bool(events and events[-1].kind == "cancel")
        if cancelled != (kind == "restore"):
            raise ValueError("La compra ya está en ese estado.")
        if not reason.strip():
            raise ValueError("Escribe el motivo del cambio.")
        dates = [day for day in (purchase["paid_on"], purchase["received_on"]) if day] or [purchase["created_on"]]
        if events:
            dates.append(events[-1].on.isoformat())
        if on.isoformat() < max(dates):
            raise ValueError("La fecha debe ser igual o posterior a la compra y a su último cambio de estado.")
        if kind == "cancel" and (dependency := cls._dependency(connection, purchase["id"])):
            raise ValueError(dependency)

    @staticmethod
    def _events(connection: sqlite3.Connection, purchase_id: str) -> tuple[PurchaseEvent, ...]:
        return tuple(
            PurchaseEvent(
                item["kind"],
                date.fromisoformat(item["occurred_on"]),
                item["reason"],
                datetime.fromisoformat(item["created_at"]),
            )
            for item in connection.execute(
                "SELECT * FROM purchase_event WHERE purchase_id = ? ORDER BY rowid", (purchase_id,)
            )
        )

    @staticmethod
    def _source_cancelled(connection: sqlite3.Connection, sale_id: str | None) -> bool:
        return (
            connection.execute("SELECT 1 FROM sale_cancellation WHERE sale_id = ?", (sale_id,)).fetchone() is not None
        )

    @staticmethod
    def _dependency(connection: sqlite3.Connection, purchase_id: str) -> str | None:
        if connection.execute("SELECT 1 FROM expense WHERE purchase_id = ?", (purchase_id,)).fetchone():
            return "La compra tiene un gasto de envío vinculado. Su cancelación está pendiente de definición."
        rows = connection.execute(
            """
            SELECT l.id, l.product_id,
                   EXISTS (SELECT 1 FROM sale_cost_allocation WHERE lot_id = l.id)
                     OR EXISTS (SELECT 1 FROM sale_cost_revision WHERE lot_id = l.id)
                     OR EXISTS (SELECT 1 FROM inventory_shortage_use WHERE lot_id = l.id) AS used
            FROM inventory_lot AS l JOIN purchase_line AS p ON p.id = l.purchase_line_id WHERE p.purchase_id = ?
            """,
            (purchase_id,),
        ).fetchall()
        if any(row["used"] for row in rows):
            return (
                "La compra tiene unidades vendidas, costeadas o aplicadas a faltantes. Su cancelación está pendiente."
            )
        lot_ids = {row["id"] for row in rows}
        for product_id in {row["product_id"] for row in rows}:
            if any(lot["id"] in lot_ids and reserved for lot, reserved in stock_reservations(connection, product_id)):
                return "Esta compra cubre faltantes. Su cancelación está pendiente de definición."
        return None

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
        return record_operation(
            self._path, key, kind, lambda connection: save(connection, audit_timestamp(self._clock()))
        )

    @staticmethod
    def _lines(connection: sqlite3.Connection, purchase_id: str) -> tuple[StoredPurchaseLine, ...]:
        rows = connection.execute(
            """
            SELECT pl.*, p.name,
                   CASE WHEN a.cost_unknown = 0 THEN a.unit_cost_minor END AS prior_unit_cost_minor,
                   CASE WHEN a.id IS NOT NULL THEN pl.quantity - COALESCE((
                       SELECT SUM(r.quantity) FROM sale_cost_revision AS r WHERE r.allocation_id = a.id
                   ), 0) END AS pending_quantity
            FROM purchase_line AS pl JOIN product AS p ON p.id = pl.product_id
            LEFT JOIN sale_cost_allocation AS a ON a.provisional_line_id = pl.id
            WHERE pl.purchase_id = ? ORDER BY pl.rowid
            """,
            (purchase_id,),
        )
        return tuple(
            StoredPurchaseLine(
                row["id"],
                row["name"],
                PurchaseLine(row["product_id"], row["quantity"], row["unit_cost_minor"]),
                row["prior_unit_cost_minor"],
                row["pending_quantity"],
            )
            for row in rows
        )

    @staticmethod
    def _receive(
        connection: sqlite3.Connection, line_id: str, line: PurchaseLine, received_on: date, timestamp: str
    ) -> str:
        stock = registered_stock(connection, line.product_id)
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

        return lot_id

    def _shipping(
        self, connection: sqlite3.Connection, purchase_id: str, dates: PurchaseDates, amount_minor: int
    ) -> None:
        shipping = Expense("Envío", amount_minor, dates.received_on, dates.paid_on, True, purchase_id)
        if shipping.amount_minor:
            self._insert_expense(connection, shipping)

    @staticmethod
    def _insert_expense(connection: sqlite3.Connection, expense: Expense) -> str:
        if expense.purchase_id is not None:
            purchase = connection.execute(
                """
                SELECT status FROM purchase WHERE id = ?
                  AND NOT EXISTS (SELECT 1 FROM cancelled_purchase WHERE purchase_id = purchase.id)
                """,
                (expense.purchase_id,),
            ).fetchone()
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
