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
from alessa.domain.sales import FifoLot, SaleDraft, SaleLine, allocate_fifo


@dataclass(frozen=True, slots=True)
class RecordedSale:
    customer: str
    sold_on: date
    total_minor: int
    shortages: tuple[tuple[str, int], ...]


class Sales:
    def __init__(self, path: Path, clock: Callable[[], datetime] | None = None) -> None:
        self._path = path
        self._clock = clock or (lambda: datetime.now(UTC))
        initialize(path)

    def today(self) -> date:
        return business_today(self._clock)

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
                self._allocate_line(connection, sale_id, line_id, line, provisional_id, now)
            self._save_collection(connection, sale_id, draft, timestamp)
            return sale_id

        return record_operation(self._path, key, "sale", save)

    def sales(self, sale_id: str | None = None) -> list[RecordedSale]:
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            rows = connection.execute(
                """
                SELECT s.id, s.sold_on, s.total_minor, c.name FROM sale AS s JOIN customer AS c ON c.id = s.customer_id
                WHERE ? IS NULL OR s.id = ?
                ORDER BY s.sold_on DESC, s.created_at DESC, s.id
                """,
                (sale_id, sale_id),
            ).fetchall()
            return [
                RecordedSale(
                    row["name"],
                    date.fromisoformat(row["sold_on"]),
                    row["total_minor"],
                    self._shortages(connection, row["id"]),
                )
                for row in rows
            ]

    @staticmethod
    def _shortages(connection: sqlite3.Connection, sale_id: str) -> tuple[tuple[str, int], ...]:
        rows = connection.execute(
            """
            SELECT p.name, SUM(pl.quantity) AS quantity
            FROM purchase AS pu
            JOIN purchase_line AS pl ON pl.purchase_id = pu.id
            JOIN product AS p ON p.id = pl.product_id
            WHERE pu.source_sale_id = ?
            GROUP BY p.id
            ORDER BY p.name_key
            """,
            (sale_id,),
        )
        return tuple((row["name"], row["quantity"]) for row in rows)

    @staticmethod
    def _save_line(
        connection: sqlite3.Connection, sale_id: str, position: int, line: SaleLine, sold_on: date, timestamp: str
    ) -> str:
        line_id = str(uuid4())
        stock = connection.execute(
            "SELECT COALESCE(SUM(quantity_delta), 0) FROM inventory_movement WHERE product_id = ?", (line.product_id,)
        ).fetchone()[0]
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

    @staticmethod
    def _available_lots(connection: sqlite3.Connection, product_id: str) -> list[FifoLot]:
        rows = connection.execute(
            """
            SELECT l.id, l.unit_cost_minor,
                   l.quantity_received - l.quantity_applied_to_shortage - COALESCE(SUM(a.quantity), 0) AS available
            FROM inventory_lot AS l
            LEFT JOIN sale_cost_allocation AS a ON a.lot_id = l.id
            WHERE l.product_id = ?
            GROUP BY l.id
            HAVING available > 0
            ORDER BY l.stocked_on, l.recorded_at, l.id
            """,
            (product_id,),
        )
        return [FifoLot(row["id"], row["available"], row["unit_cost_minor"]) for row in rows]

    def _allocate_line(
        self,
        connection: sqlite3.Connection,
        sale_id: str,
        line_id: str,
        line: SaleLine,
        provisional_id: str,
        now: datetime,
    ) -> None:
        allocations, missing = allocate_fifo(line.quantity, self._available_lots(connection, line.product_id))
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
            (provisional_line_id, purchase_id, line.product_id, missing, line.unit_price_minor, line_id),
        )
        connection.execute(
            """
            INSERT INTO sale_cost_allocation (id, sale_line_id, quantity, unit_cost_minor, provisional_line_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (str(uuid4()), line_id, missing, line.unit_price_minor, provisional_line_id),
        )

    @staticmethod
    def _save_collection(connection: sqlite3.Connection, sale_id: str, draft: SaleDraft, timestamp: str) -> None:
        if draft.initial_minor or draft.mode == "installments":
            connection.execute(
                """
                INSERT INTO payment (id, sale_id, kind, amount_minor, received_on, created_at)
                VALUES (?, ?, 'initial', ?, ?, ?)
                """,
                (str(uuid4()), sale_id, draft.initial_minor, draft.received_on.isoformat(), timestamp),
            )
        due_on = draft.due_on
        if due_on is not None:
            connection.execute(
                """
                INSERT INTO receivable_schedule (id, sale_id, due_on, expected_minor, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (str(uuid4()), sale_id, due_on.isoformat(), draft.expected_minor, timestamp),
            )
