import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import uuid4

from alessa.database import connect, initialize, record_operation
from alessa.domain.catalog import SQLITE_MAX_INTEGER
from alessa.domain.dates import audit_timestamp, business_today
from alessa.domain.finance.balances import SaleBalance
from alessa.domain.finance.sales import adjusted_balance, corrected_balance, initial_due_date
from alessa.domain.sales import SaleDraft, SaleLine, SaleMode, allocate_fifo
from alessa.inventory import available_lots, record_shortage_use, registered_stock, reverse_movements


@dataclass(frozen=True, slots=True)
class RecordedSale:
    id: str
    customer: str
    sold_on: date
    total_minor: int
    shortages: tuple[tuple[str, int], ...]
    cancelled: bool


@dataclass(frozen=True, slots=True)
class CollectionDate:
    due_on: date
    expected_minor: int | None = None

    def __post_init__(self) -> None:
        if self.expected_minor is not None and not 0 <= self.expected_minor <= SQLITE_MAX_INTEGER:
            raise ValueError("Escribe un importe esperado válido.")


@dataclass(frozen=True, slots=True)
class Receivable:
    sale_id: str
    customer: str
    mode: SaleMode
    outstanding_minor: int
    target: CollectionDate


@dataclass(frozen=True, slots=True)
class ScheduleEntry:
    target: CollectionDate
    created_at: datetime
    superseded_at: datetime | None


@dataclass(frozen=True, slots=True)
class PaymentEntry:
    amount_minor: int
    received_on: date
    created_at: datetime


@dataclass(frozen=True, slots=True)
class PaymentHistory:
    id: str
    initial: bool
    original: PaymentEntry
    corrections: tuple[PaymentEntry, ...]

    @property
    def effective(self) -> PaymentEntry:
        return self.corrections[-1] if self.corrections else self.original


@dataclass(frozen=True, slots=True)
class PriceAdjustment:
    previous_total_minor: int
    new_total_minor: int
    reason: str
    created_at: datetime
    previous_mode: SaleMode
    new_mode: SaleMode
    delta_minor: int


@dataclass(frozen=True, slots=True)
class SaleCancellation:
    on: date
    reason: str
    total_minor: int
    created_at: datetime
    refunded_on: date | None
    refund_minor: int
    refund_due_minor: int


@dataclass(frozen=True, slots=True)
class SaleCost:
    id: str
    product: str
    quantity: int
    unit_cost_minor: int | None
    prior_unit_cost_minor: int | None
    revised_at: datetime | None
    original_lot_on: date | None


@dataclass(frozen=True, slots=True)
class SaleDetail:
    id: str
    customer: str
    sold_on: date
    mode: SaleMode
    original_total_minor: int
    balance: SaleBalance
    payments: tuple[PaymentHistory, ...]
    schedule: tuple[ScheduleEntry, ...]
    adjustments: tuple[PriceAdjustment, ...]
    costs: tuple[SaleCost, ...]
    cancellation: SaleCancellation | None

    @property
    def outstanding_minor(self) -> int:
        return 0 if self.cancellation else self.balance.outstanding_minor

    @property
    def next_collection(self) -> CollectionDate | None:
        return next((item.target for item in self.schedule if item.superseded_at is None), None)


class Sales:
    def __init__(self, path: Path, clock: Callable[[], datetime] | None = None) -> None:
        self._path = path
        self._clock = clock or (lambda: datetime.now(UTC))
        initialize(path)

    def today(self) -> date:
        return business_today(self._clock)

    def available_on(self, product_ids: set[str], sold_on: date) -> dict[str, int]:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            return {
                product_id: sum(lot.available for lot in available_lots(connection, product_id, sold_on))
                for product_id in product_ids
            }

    def add_sale(self, key: str, draft: SaleDraft) -> str:
        def save(connection: sqlite3.Connection) -> str:
            now = audit_timestamp(self._clock())
            sale_id = str(uuid4())
            balance = draft.balance
            timestamp = now.isoformat()
            connection.execute(
                """
                INSERT INTO sale (id, customer_id, sold_on, mode, original_total_minor, total_minor, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sale_id,
                    draft.customer_id,
                    draft.sold_on.isoformat(),
                    draft.mode,
                    balance.total_minor,
                    balance.total_minor,
                    timestamp,
                    timestamp,
                ),
            )
            provisional_id = str(uuid4())
            for position, line in enumerate(draft.lines):
                line_id = self._save_line(connection, sale_id, position, line, draft.sold_on, timestamp)
                self._allocate_line(connection, sale_id, line_id, line, provisional_id, now, draft.sold_on)
            record_shortage_use(connection, {line.product_id for line in draft.lines}, timestamp)
            self._save_collection(connection, sale_id, draft, now)
            return sale_id

        return record_operation(self._path, key, "sale", save)

    def sales(self, sale_id: str | None = None) -> list[RecordedSale]:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            rows = connection.execute(
                """
                SELECT s.id, s.sold_on, s.total_minor, c.name, sc.sale_id IS NOT NULL AS cancelled
                FROM sale AS s JOIN customer AS c ON c.id = s.customer_id
                LEFT JOIN sale_cancellation AS sc ON sc.sale_id = s.id
                WHERE ? IS NULL OR s.id = ?
                ORDER BY s.sold_on DESC, s.created_at DESC, s.id
                """,
                (sale_id, sale_id),
            ).fetchall()
            return [
                RecordedSale(
                    row["id"],
                    row["name"],
                    date.fromisoformat(row["sold_on"]),
                    row["total_minor"],
                    self._shortages(connection, row["id"]),
                    bool(row["cancelled"]),
                )
                for row in rows
            ]

    def detail(self, sale_id: str) -> SaleDetail:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            row, balance = self._collection_state(connection, sale_id, include_cancelled=True)
            payments = connection.execute("SELECT * FROM payment WHERE sale_id = ? ORDER BY rowid", (sale_id,))
            schedules = connection.execute(
                "SELECT * FROM receivable_schedule WHERE sale_id = ? ORDER BY rowid", (sale_id,)
            )
            adjustments = connection.execute(
                "SELECT * FROM sale_adjustment WHERE sale_id = ? ORDER BY rowid", (sale_id,)
            )
            return SaleDetail(
                sale_id,
                row["customer"],
                date.fromisoformat(row["sold_on"]),
                row["mode"],
                row["original_total_minor"],
                balance,
                tuple(self._payment_history(connection, payment) for payment in payments),
                tuple(
                    ScheduleEntry(
                        CollectionDate(date.fromisoformat(item["due_on"]), item["expected_minor"]),
                        datetime.fromisoformat(item["created_at"]),
                        datetime.fromisoformat(item["superseded_at"]) if item["superseded_at"] else None,
                    )
                    for item in schedules
                ),
                tuple(
                    PriceAdjustment(
                        item["previous_total_minor"],
                        item["new_total_minor"],
                        item["reason"],
                        datetime.fromisoformat(item["created_at"]),
                        item["previous_mode"],
                        item["new_mode"],
                        item["delta_minor"],
                    )
                    for item in adjustments
                ),
                self._costs(connection, sale_id),
                self._cancellation(connection, sale_id),
            )

    def receivables(self) -> list[Receivable]:
        with closing(connect(self._path)) as connection:
            rows = connection.execute(
                """
                WITH scheduled AS (
                    SELECT s.id, c.name AS customer, s.mode, s.sold_on, r.due_on, r.expected_minor,
                           s.total_minor - (SELECT COALESCE(SUM(amount_minor), 0)
                                            FROM effective_payment WHERE sale_id = s.id) AS outstanding_minor
                    FROM receivable_schedule AS r
                    JOIN sale AS s ON s.id = r.sale_id
                    JOIN customer AS c ON c.id = s.customer_id
                    WHERE r.superseded_at IS NULL
                      AND NOT EXISTS (SELECT 1 FROM sale_cancellation AS sc WHERE sc.sale_id = s.id)
                )
                SELECT * FROM scheduled WHERE outstanding_minor > 0 ORDER BY due_on, sold_on, id
                """
            )
            return [
                Receivable(
                    row["id"],
                    row["customer"],
                    row["mode"],
                    row["outstanding_minor"],
                    CollectionDate(date.fromisoformat(row["due_on"]), row["expected_minor"]),
                )
                for row in rows
            ]

    def add_payment(
        self, key: str, sale_id: str, amount_minor: int, received_on: date, target: CollectionDate | None = None
    ) -> str:
        def save(connection: sqlite3.Connection) -> str:
            _, balance = self._collection_state(connection, sale_id)
            after = balance.with_payment(amount_minor)
            timestamp = self._timestamp()
            payment_id = self._insert_payment(connection, sale_id, "payment", amount_minor, received_on, timestamp)
            self._replace_collection(connection, sale_id, after, target, timestamp)
            return payment_id

        return record_operation(self._path, key, "payment", save)

    def correct_payment(
        self,
        key: str,
        sale_id: str,
        payment_id: str,
        amount_minor: int,
        received_on: date,
        target: CollectionDate | None = None,
    ) -> str:
        def save(connection: sqlite3.Connection) -> str:
            _, balance = self._collection_state(connection, sale_id)
            payment = connection.execute(
                "SELECT * FROM effective_payment WHERE sale_id = ? AND id = ?", (sale_id, payment_id)
            ).fetchone()
            if payment is None:
                raise ValueError("El pago no pertenece a esta venta.")
            after = corrected_balance(
                balance, payment["amount_minor"], amount_minor, initial=payment["kind"] == "initial"
            )
            received = received_on.isoformat()
            if amount_minor == payment["amount_minor"] and received == payment["received_on"]:
                raise ValueError("Cambia el importe o la fecha del pago para guardar una corrección.")
            correction_id = str(uuid4())
            timestamp = self._timestamp()
            connection.execute(
                """
                INSERT INTO payment_correction (id, payment_id, revision, amount_minor, received_on, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (correction_id, payment_id, payment["revision"] + 1, amount_minor, received, timestamp),
            )
            if balance.is_settled != after.is_settled:
                self._replace_collection(connection, sale_id, after, target, timestamp)
            return correction_id

        return record_operation(self._path, key, "payment_correction", save)

    def reschedule(self, key: str, sale_id: str, target: CollectionDate) -> str:
        def save(connection: sqlite3.Connection) -> str:
            _, balance = self._collection_state(connection, sale_id)
            if balance.is_settled:
                raise ValueError("La venta está liquidada.")
            current = connection.execute(
                "SELECT due_on, expected_minor FROM receivable_schedule WHERE sale_id = ? AND superseded_at IS NULL",
                (sale_id,),
            ).fetchone()
            if current is not None and tuple(current) == (target.due_on.isoformat(), target.expected_minor):
                raise ValueError("Cambia la fecha de cobro o el importe esperado para guardar la reprogramación.")
            self._replace_collection(connection, sale_id, balance, target, self._timestamp())
            return sale_id

        return record_operation(self._path, key, "reschedule", save)

    def adjust_total(
        self,
        key: str,
        sale_id: str,
        total_minor: int,
        reason: str,
        *,
        convert_to_installments: bool = False,
        target: CollectionDate | None = None,
    ) -> str:
        def save(connection: sqlite3.Connection) -> str:
            row, balance = self._collection_state(connection, sale_id)
            if total_minor > SQLITE_MAX_INTEGER:
                raise ValueError("El total supera el importe máximo permitido.")
            after = adjusted_balance(balance, total_minor)
            previous_mode = row["mode"]
            new_mode = "installments" if convert_to_installments else previous_mode
            if after == balance and new_mode == previous_mode:
                raise ValueError("Cambia el total o la modalidad para guardar un ajuste.")
            if not reason.strip():
                raise ValueError("Escribe el motivo del ajuste.")
            adjustment_id = str(uuid4())
            timestamp = self._timestamp()
            connection.execute(
                """
                INSERT INTO sale_adjustment
                    (id, sale_id, previous_total_minor, new_total_minor, reason, created_at, previous_mode, new_mode)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    adjustment_id,
                    sale_id,
                    balance.total_minor,
                    total_minor,
                    reason.strip(),
                    timestamp,
                    previous_mode,
                    new_mode,
                ),
            )
            connection.execute(
                "UPDATE sale SET total_minor = ?, mode = ?, updated_at = ? WHERE id = ?",
                (total_minor, new_mode, timestamp, sale_id),
            )
            if balance.is_settled != after.is_settled:
                self._replace_collection(connection, sale_id, after, target, timestamp)
            return adjustment_id

        return record_operation(self._path, key, "sale_adjustment", save)

    def cancel_sale(
        self,
        key: str,
        sale_id: str,
        cancelled_on: date,
        reason: str,
        refunded_on: date | None = None,
        *,
        expected_refund_minor: int | None = None,
    ) -> str:
        def save(connection: sqlite3.Connection) -> str:
            row, balance = self._collection_state(connection, sale_id)
            if cancelled_on.isoformat() < row["sold_on"]:
                raise ValueError("La cancelación no puede ser anterior a la venta.")
            if not reason.strip():
                raise ValueError("Escribe el motivo de la cancelación.")
            if expected_refund_minor is not None and expected_refund_minor != balance.paid_minor:
                raise ValueError("Los pagos cambiaron. Abre el detalle y confirma el nuevo importe a reembolsar.")
            timestamp = self._timestamp()
            connection.execute(
                "INSERT INTO sale_cancellation VALUES (?, ?, ?, ?, ?, ?)",
                (sale_id, cancelled_on.isoformat(), balance.total_minor, balance.paid_minor, reason.strip(), timestamp),
            )
            if refunded_on is not None:
                self._record_refund(connection, sale_id, balance.paid_minor, refunded_on)
            self._replace_collection(connection, sale_id, SaleBalance(0), None, timestamp)
            movements = connection.execute(
                """
                SELECT m.* FROM inventory_movement AS m JOIN sale_line AS l ON l.id = m.sale_line_id
                WHERE l.sale_id = ? ORDER BY l.position
                """,
                (sale_id,),
            ).fetchall()
            products = reverse_movements(connection, movements, cancelled_on, timestamp, cancelled_sale_id=sale_id)
            record_shortage_use(connection, products, timestamp)
            return sale_id

        return record_operation(self._path, key, f"cancel_sale:{sale_id}", save)

    def refund_sale(self, key: str, sale_id: str, refunded_on: date) -> str:
        def save(connection: sqlite3.Connection) -> str:
            cancellation = self._cancellation(connection, sale_id)
            if cancellation is None or cancellation.refunded_on is not None:
                raise ValueError("La venta no tiene un reembolso pendiente.")
            self._record_refund(connection, sale_id, cancellation.refund_due_minor, refunded_on)
            return sale_id

        return record_operation(self._path, key, f"refund_sale:{sale_id}", save)

    @staticmethod
    def _record_refund(connection: sqlite3.Connection, sale_id: str, refund_minor: int, refunded_on: date) -> None:
        if not refund_minor:
            raise ValueError("Esta venta no tiene pagos que reembolsar.")
        last_payment = connection.execute(
            "SELECT MAX(received_on) FROM effective_payment WHERE sale_id = ? AND amount_minor > 0", (sale_id,)
        ).fetchone()[0]
        if refunded_on.isoformat() < last_payment:
            raise ValueError("La fecha de reembolso no puede ser anterior al último pago que se devuelve.")
        connection.execute("INSERT INTO sale_refund VALUES (?, ?, ?)", (sale_id, refunded_on.isoformat(), refund_minor))

    @staticmethod
    def _cancellation(connection: sqlite3.Connection, sale_id: str) -> SaleCancellation | None:
        row = connection.execute(
            """
            SELECT s.*, r.refunded_on, COALESCE(r.amount_minor, 0) AS refund_minor FROM sale_cancellation AS s
            LEFT JOIN sale_refund AS r ON r.sale_id = s.sale_id WHERE s.sale_id = ?
            """,
            (sale_id,),
        ).fetchone()
        if row is None:
            return None
        return SaleCancellation(
            date.fromisoformat(row["cancelled_on"]),
            row["reason"],
            row["total_minor"],
            datetime.fromisoformat(row["created_at"]),
            date.fromisoformat(row["refunded_on"]) if row["refunded_on"] else None,
            row["refund_minor"],
            row["refund_due_minor"],
        )

    @staticmethod
    def _costs(connection: sqlite3.Connection, sale_id: str) -> tuple[SaleCost, ...]:
        rows = connection.execute(
            """
            SELECT a.*, p.name FROM effective_sale_cost AS a JOIN sale_line AS l ON l.id = a.sale_line_id
            JOIN product AS p ON p.id = a.product_id WHERE a.sale_id = ? ORDER BY l.position, a.id, a.revision_id
            """,
            (sale_id,),
        )
        return tuple(
            SaleCost(
                row["id"],
                row["name"],
                row["quantity"],
                row["unit_cost_minor"],
                row["prior_unit_cost_minor"],
                datetime.fromisoformat(row["revised_at"]) if row["revised_at"] else None,
                date.fromisoformat(row["original_lot_on"]) if row["original_lot_on"] else None,
            )
            for row in rows
        )

    def _timestamp(self) -> str:
        return audit_timestamp(self._clock()).isoformat()

    @staticmethod
    def _collection_state(
        connection: sqlite3.Connection, sale_id: str, *, include_cancelled: bool = False
    ) -> tuple[sqlite3.Row, SaleBalance]:
        row = connection.execute(
            """
            SELECT s.*, c.name AS customer,
                   EXISTS (SELECT 1 FROM sale_cancellation AS sc WHERE sc.sale_id = s.id) AS cancelled,
                   (SELECT COALESCE(SUM(amount_minor), 0) FROM effective_payment WHERE sale_id = s.id) AS paid_minor
            FROM sale AS s JOIN customer AS c ON c.id = s.customer_id WHERE s.id = ?
            """,
            (sale_id,),
        ).fetchone()
        if row is None:
            raise ValueError("No se encontró la venta.")
        if row["cancelled"] and not include_cancelled:
            raise ValueError("La venta está cancelada.")
        return row, SaleBalance(row["total_minor"], row["paid_minor"])

    @staticmethod
    def _payment_history(connection: sqlite3.Connection, payment: sqlite3.Row) -> PaymentHistory:
        def entry(row: sqlite3.Row) -> PaymentEntry:
            return PaymentEntry(
                row["amount_minor"], date.fromisoformat(row["received_on"]), datetime.fromisoformat(row["created_at"])
            )

        revisions = connection.execute(
            "SELECT * FROM payment_correction WHERE payment_id = ? ORDER BY revision", (payment["id"],)
        )
        return PaymentHistory(
            payment["id"], payment["kind"] == "initial", entry(payment), tuple(entry(row) for row in revisions)
        )

    @classmethod
    def _replace_collection(
        cls,
        connection: sqlite3.Connection,
        sale_id: str,
        balance: SaleBalance,
        target: CollectionDate | None,
        timestamp: str,
    ) -> None:
        if balance.is_settled:
            target = None
        elif target is None:
            raise ValueError("Captura la nueva fecha de cobro para el saldo pendiente.")
        connection.execute(
            "UPDATE receivable_schedule SET superseded_at = ? WHERE sale_id = ? AND superseded_at IS NULL",
            (timestamp, sale_id),
        )
        if target is not None:
            cls._insert_collection(connection, sale_id, target, timestamp)

    @staticmethod
    def _shortages(connection: sqlite3.Connection, sale_id: str) -> tuple[tuple[str, int], ...]:
        rows = connection.execute(
            """
            SELECT p.name, a.quantity
            FROM effective_sale_cost AS a JOIN product AS p ON p.id = a.product_id
            WHERE a.sale_id = ? AND a.lot_id IS NULL
            ORDER BY p.name_key
            """,
            (sale_id,),
        )
        totals: dict[str, int] = {}
        for row in rows:
            totals[row["name"]] = totals.get(row["name"], 0) + row["quantity"]
        return tuple(totals.items())

    @staticmethod
    def _save_line(
        connection: sqlite3.Connection, sale_id: str, position: int, line: SaleLine, sold_on: date, timestamp: str
    ) -> str:
        line_id = str(uuid4())
        stock = registered_stock(connection, line.product_id)
        if stock - line.quantity < -SQLITE_MAX_INTEGER:
            raise ValueError("La cantidad vendida supera el límite de faltantes del producto.")
        connection.execute(
            "INSERT INTO sale_line VALUES (?, ?, ?, ?, ?, ?)",
            (line_id, sale_id, line.product_id, position, line.quantity, line.unit_price_minor),
        )
        connection.execute(
            """
            INSERT INTO inventory_movement (id, product_id, kind, sale_line_id, quantity_delta, occurred_on, recorded_at)
            VALUES (?, ?, 'sale', ?, ?, ?, ?)
            """,
            (str(uuid4()), line.product_id, line_id, -line.quantity, sold_on.isoformat(), timestamp),
        )
        return line_id

    def _allocate_line(
        self,
        connection: sqlite3.Connection,
        sale_id: str,
        line_id: str,
        line: SaleLine,
        provisional_id: str,
        now: datetime,
        sold_on: date,
    ) -> None:
        allocations, missing = allocate_fifo(line.quantity, available_lots(connection, line.product_id, sold_on))
        connection.executemany(
            """
            INSERT INTO sale_cost_allocation (id, sale_line_id, quantity, unit_cost_minor, lot_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(str(uuid4()), line_id, lot.available, lot.unit_cost_minor, lot.id) for lot in allocations],
        )
        if missing:
            self._add_provisional(connection, sale_id, provisional_id, line_id, line, missing, now)

    @staticmethod
    def _add_provisional(
        connection: sqlite3.Connection,
        sale_id: str,
        purchase_id: str,
        line_id: str,
        line: SaleLine,
        missing: int,
        now: datetime,
    ) -> None:
        timestamp = now.isoformat()
        connection.execute(
            """
            INSERT INTO purchase (id, source_sale_id, created_on, status, created_at, updated_at)
            VALUES (?, ?, ?, 'pending_confirmation', ?, ?)
            ON CONFLICT(id) DO NOTHING
            """,
            (purchase_id, sale_id, business_today(lambda: now).isoformat(), timestamp, timestamp),
        )
        provisional_line_id = str(uuid4())
        connection.execute(
            """
            INSERT INTO purchase_line (id, purchase_id, product_id, quantity, unit_cost_minor, source_sale_line_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (provisional_line_id, purchase_id, line.product_id, missing, 0, line_id),
        )
        connection.execute(
            """
            INSERT INTO sale_cost_allocation (id, sale_line_id, quantity, unit_cost_minor, provisional_line_id, cost_unknown)
            VALUES (?, ?, ?, 0, ?, 1)
            """,
            (str(uuid4()), line_id, missing, provisional_line_id),
        )

    @classmethod
    def _save_collection(cls, connection: sqlite3.Connection, sale_id: str, draft: SaleDraft, now: datetime) -> None:
        timestamp = now.isoformat()
        if draft.initial_minor or draft.mode == "installments":
            cls._insert_payment(connection, sale_id, "initial", draft.initial_minor, draft.received_on, timestamp)
        due_on = initial_due_date(draft.balance, draft.mode, business_today(lambda: now), draft.due_on)
        if due_on is not None:
            cls._insert_collection(connection, sale_id, CollectionDate(due_on, draft.expected_minor), timestamp)

    @staticmethod
    def _insert_payment(
        connection: sqlite3.Connection, sale_id: str, kind: str, amount_minor: int, received_on: date, timestamp: str
    ) -> str:
        payment_id = str(uuid4())
        connection.execute(
            """
            INSERT INTO payment (id, sale_id, kind, amount_minor, received_on, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (payment_id, sale_id, kind, amount_minor, received_on.isoformat(), timestamp),
        )
        return payment_id

    @staticmethod
    def _insert_collection(
        connection: sqlite3.Connection, sale_id: str, target: CollectionDate, timestamp: str
    ) -> None:
        connection.execute(
            """
            INSERT INTO receivable_schedule (id, sale_id, due_on, expected_minor, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (str(uuid4()), sale_id, target.due_on.isoformat(), target.expected_minor, timestamp),
        )
