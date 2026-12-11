import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal

from alessa.database import connect, initialize
from alessa.domain.dates import BUSINESS_ZONE, business_today
from alessa.domain.finance.money import from_minor_units
from alessa.domain.finance.statistics import Period, ReportLine, StatisticsReport


class Statistics:
    def __init__(self, path: Path, clock: Callable[[], datetime] | None = None) -> None:
        self._path = path
        self._clock = clock or (lambda: datetime.now(UTC))
        initialize(path)

    def suggested_period(self) -> Period:
        today = business_today(self._clock)
        with closing(connect(self._path)) as connection:
            first = connection.execute(
                """
                WITH days(day) AS (
                    SELECT sold_on FROM sale
                    UNION ALL SELECT received_on FROM purchase
                    UNION ALL SELECT paid_on FROM purchase
                    UNION ALL SELECT created_on FROM purchase WHERE status = 'pending_confirmation'
                    UNION ALL SELECT incurred_on FROM expense
                    UNION ALL SELECT paid_on FROM expense
                    UNION ALL SELECT received_on FROM effective_payment
                    UNION ALL SELECT cancelled_on FROM sale_cancellation
                    UNION ALL SELECT refunded_on FROM sale_refund
                    UNION ALL SELECT occurred_on FROM purchase_event
                )
                SELECT MIN(day) FROM days
                """
            ).fetchone()[0]
        start = date.fromisoformat(first) if first is not None else today
        # Include the earliest recorded day even when every record is future-dated.
        return Period(start, max(start, today))

    def report(self, period: Period) -> StatisticsReport:
        dates = (period.start.isoformat(), period.end.isoformat())
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            return StatisticsReport(
                period=period,
                sales=self._lines(
                    connection.execute(
                        """
                    SELECT s.id, s.sold_on, c.name, s.original_total_minor, 1
                    FROM sale AS s JOIN customer AS c ON c.id = s.customer_id
                    WHERE s.sold_on BETWEEN ? AND ? ORDER BY s.sold_on, s.id
                    """,
                        dates,
                    )
                ),
                collected=self._lines(
                    connection.execute(
                        """
                    SELECT p.id, p.received_on, c.name, p.amount_minor, 1
                    FROM effective_payment AS p JOIN sale AS s ON s.id = p.sale_id
                    JOIN customer AS c ON c.id = s.customer_id
                    WHERE p.received_on BETWEEN ? AND ? AND p.amount_minor > 0 ORDER BY p.received_on, p.id
                    """,
                        dates,
                    )
                ),
                receivable=self._balances(connection),
                purchases=self._lines(
                    connection.execute(
                        """
                    SELECT p.id, p.paid_on, pr.name, l.unit_cost_minor, l.quantity
                    FROM purchase AS p JOIN purchase_line AS l ON l.purchase_id = p.id
                    JOIN product AS pr ON pr.id = l.product_id
                    WHERE p.status = 'paid' AND p.paid_on BETWEEN ? AND ? ORDER BY p.paid_on, l.id
                    """,
                        dates,
                    )
                ),
                shipping=self._expenses(connection, dates, shipping=True),
                expenses=self._expenses(connection, dates, shipping=False),
                costs=self._costs(connection, dates, reversing=False),
                price_adjustments=self._adjustments(connection, dates),
                cancelled_sales=self._cancellations(connection, dates),
                refunds=self._lines(
                    connection.execute(
                        """
                    SELECT s.id, r.refunded_on, c.name, r.amount_minor, 1
                    FROM sale_refund AS r JOIN sale AS s ON s.id = r.sale_id JOIN customer AS c ON c.id = s.customer_id
                    WHERE r.refunded_on BETWEEN ? AND ? ORDER BY r.refunded_on, s.id
                    """,
                        dates,
                    )
                ),
                cancelled_purchases=self._purchase_events(connection, dates, "cancel"),
                restored_purchases=self._purchase_events(connection, dates, "restore"),
                reversed_costs=self._costs(connection, dates, reversing=True),
            )

    @staticmethod
    def _lines(rows: sqlite3.Cursor) -> tuple[ReportLine, ...]:
        return tuple(
            ReportLine(reference, date.fromisoformat(day), description, amount, quantity)
            for reference, day, description, amount, quantity in rows
        )

    @classmethod
    def _balances(cls, connection: sqlite3.Connection) -> tuple[ReportLine, ...]:
        return cls._lines(
            connection.execute(
                """
            WITH balances AS (
                SELECT s.id, s.sold_on, c.name,
                       s.total_minor - (SELECT COALESCE(SUM(amount_minor), 0)
                                        FROM effective_payment WHERE sale_id = s.id) AS outstanding_minor
                FROM sale AS s JOIN customer AS c ON c.id = s.customer_id
                WHERE NOT EXISTS (SELECT 1 FROM sale_cancellation AS sc WHERE sc.sale_id = s.id)
            )
            SELECT id, sold_on, name, outstanding_minor, 1 FROM balances
            WHERE outstanding_minor > 0 ORDER BY sold_on, id
            """
            )
        )

    @staticmethod
    def _adjustments(connection: sqlite3.Connection, dates: tuple[str, str]) -> tuple[ReportLine, ...]:
        return tuple(
            ReportLine(
                row["sale_id"],
                date.fromisoformat(row["sold_on"]),
                row["name"],
                row["delta_minor"],
                event_on=_business_date(row["created_at"]),
                note=f"${from_minor_units(row['previous_total_minor'])} → "
                f"${from_minor_units(row['new_total_minor'])} · {row['reason']}",
            )
            for row in connection.execute(
                """
                SELECT a.*, s.sold_on, c.name FROM sale_adjustment AS a
                JOIN sale AS s ON s.id = a.sale_id JOIN customer AS c ON c.id = s.customer_id
                WHERE s.sold_on BETWEEN ? AND ? ORDER BY s.sold_on, s.id, a.rowid
                """,
                dates,
            )
        )

    @staticmethod
    def _cancellations(connection: sqlite3.Connection, dates: tuple[str, str]) -> tuple[ReportLine, ...]:
        return tuple(
            ReportLine(sale_id, date.fromisoformat(day), customer, amount, note=reason)
            for sale_id, day, customer, amount, reason in connection.execute(
                """
                SELECT s.id, sc.cancelled_on, c.name, sc.total_minor, sc.reason
                FROM sale_cancellation AS sc JOIN sale AS s ON s.id = sc.sale_id
                JOIN customer AS c ON c.id = s.customer_id
                WHERE sc.cancelled_on BETWEEN ? AND ? ORDER BY sc.cancelled_on, s.id
                """,
                dates,
            )
        )

    @staticmethod
    def _purchase_events(
        connection: sqlite3.Connection, dates: tuple[str, str], kind: Literal["cancel", "restore"]
    ) -> tuple[ReportLine, ...]:
        return tuple(
            ReportLine(purchase_id, date.fromisoformat(day), product, amount, quantity, note=reason)
            for purchase_id, day, product, amount, quantity, reason in connection.execute(
                """
                SELECT pl.purchase_id, e.occurred_on, p.name, pl.unit_cost_minor, pl.quantity, e.reason
                FROM purchase_event AS e JOIN purchase AS pu ON pu.id = e.purchase_id
                JOIN purchase_line AS pl ON pl.purchase_id = pu.id JOIN product AS p ON p.id = pl.product_id
                WHERE e.paid = 1 AND e.occurred_on BETWEEN ? AND ? AND e.kind = ?
                ORDER BY e.occurred_on, e.rowid, pl.id
                """,
                (*dates, kind),
            )
        )

    @staticmethod
    def _costs(connection: sqlite3.Connection, dates: tuple[str, str], *, reversing: bool) -> tuple[ReportLine, ...]:
        rows = connection.execute(
            """
            WITH cost_lines AS (
                SELECT a.*, p.name || ' · ' || c.name AS description,
                       CASE WHEN ? THEN sc.cancelled_on ELSE s.sold_on END AS day
                FROM effective_sale_cost AS a JOIN sale AS s ON s.id = a.sale_id
                JOIN product AS p ON p.id = a.product_id JOIN customer AS c ON s.customer_id = c.id
                LEFT JOIN sale_cancellation AS sc ON sc.sale_id = s.id
            )
            SELECT * FROM cost_lines WHERE day BETWEEN ? AND ? ORDER BY day, sale_id, id, revision_id
            """,
            (reversing, *dates),
        )
        return tuple(
            ReportLine(
                row["sale_id"],
                date.fromisoformat(row["day"]),
                row["description"],
                row["unit_cost_minor"],
                row["quantity"],
                row["unit_cost_minor"] is None,
                _business_date(row["revised_at"]) if row["revised_at"] else None,
                _cost_note(row),
            )
            for row in rows
        )

    @classmethod
    def _expenses(
        cls, connection: sqlite3.Connection, dates: tuple[str, str], *, shipping: bool
    ) -> tuple[ReportLine, ...]:
        return cls._lines(
            connection.execute(
                """
            SELECT id, paid_on, name, amount_minor, 1 FROM expense
            WHERE paid_on BETWEEN ? AND ? AND is_shipping = ? ORDER BY paid_on, id
            """,
                (*dates, shipping),
            )
        )


def _business_date(timestamp: str) -> date:
    return datetime.fromisoformat(timestamp).astimezone(BUSINESS_ZONE).date()


def _cost_note(row: sqlite3.Row) -> str:
    notes = []
    if row["prior_unit_cost_minor"] is not None:
        notes.append(f"Costo histórico por unidad ${from_minor_units(row['prior_unit_cost_minor'])}")
    if row["original_lot_on"] and row["prior_unit_cost_minor"] is not None:
        notes.append(f"Recepción posterior: {row['original_lot_on']}")
    if row["revised_at"]:
        previous = "Costo pendiente → " if row["prior_unit_cost_minor"] is None else ""
        notes.append(f"{previous}Costo real vinculado · Lote {row['lot_id']}")
    return " · ".join(notes)
