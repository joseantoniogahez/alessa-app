import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

from alessa.database import connect, initialize
from alessa.domain.dates import business_today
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
                SELECT MIN(day) FROM (
                    SELECT MIN(sold_on) AS day FROM sale
                    UNION ALL
                    SELECT MIN(COALESCE(MIN(received_on, paid_on), created_on)) FROM purchase
                    UNION ALL
                    SELECT MIN(MIN(incurred_on, paid_on)) FROM expense
                )
                """
            ).fetchone()[0]
        start = date.fromisoformat(first) if first is not None else today
        return Period(start, max(start, today))

    def report(self, period: Period) -> StatisticsReport:
        dates = (period.start.isoformat(), period.end.isoformat())
        with closing(connect(self._path)) as connection, connection:
            connection.execute("BEGIN")
            sales = connection.execute(
                """
                SELECT s.id, s.sold_on, c.name, s.total_minor, 1, 0
                FROM sale AS s JOIN customer AS c ON c.id = s.customer_id
                WHERE s.sold_on BETWEEN ? AND ? ORDER BY s.sold_on, s.id
                """,
                dates,
            )
            payments = connection.execute(
                """
                SELECT p.id, p.received_on, c.name, p.amount_minor, 1, 0
                FROM effective_payment AS p JOIN sale AS s ON s.id = p.sale_id
                JOIN customer AS c ON c.id = s.customer_id
                WHERE p.received_on BETWEEN ? AND ? AND p.amount_minor > 0 ORDER BY p.received_on, p.id
                """,
                dates,
            )
            balances = connection.execute(
                """
                WITH balances AS (
                    SELECT s.id, s.sold_on, c.name,
                           s.total_minor - (SELECT COALESCE(SUM(amount_minor), 0)
                                            FROM effective_payment WHERE sale_id = s.id) AS outstanding_minor
                    FROM sale AS s JOIN customer AS c ON c.id = s.customer_id
                )
                SELECT id, sold_on, name, outstanding_minor, 1, 0 FROM balances
                WHERE outstanding_minor > 0 ORDER BY sold_on, id
                """
            )
            purchases = connection.execute(
                """
                SELECT l.id, p.paid_on, pr.name, l.unit_cost_minor, l.quantity, 0
                FROM purchase AS p JOIN purchase_line AS l ON l.purchase_id = p.id
                JOIN product AS pr ON pr.id = l.product_id
                WHERE p.status = 'paid' AND p.paid_on BETWEEN ? AND ? ORDER BY p.paid_on, l.id
                """,
                dates,
            )
            costs = connection.execute(
                """
                SELECT a.id, s.sold_on, p.name || ' · ' || c.name, a.unit_cost_minor, a.quantity,
                       a.provisional_line_id IS NOT NULL
                FROM sale AS s JOIN sale_line AS l ON l.sale_id = s.id
                JOIN sale_cost_allocation AS a ON a.sale_line_id = l.id
                JOIN product AS p ON p.id = l.product_id JOIN customer AS c ON s.customer_id = c.id
                WHERE s.sold_on BETWEEN ? AND ? ORDER BY s.sold_on, s.id, l.position, a.id
                """,
                dates,
            )
            return StatisticsReport(
                period,
                self._lines(sales),
                self._lines(payments),
                self._lines(balances),
                self._lines(purchases),
                self._expenses(connection, dates, shipping=True),
                self._expenses(connection, dates, shipping=False),
                self._lines(costs),
            )

    @staticmethod
    def _lines(rows: sqlite3.Cursor) -> tuple[ReportLine, ...]:
        return tuple(
            ReportLine(reference, date.fromisoformat(day), description, amount, quantity, bool(provisional))
            for reference, day, description, amount, quantity, provisional in rows
        )

    @classmethod
    def _expenses(
        cls, connection: sqlite3.Connection, dates: tuple[str, str], *, shipping: bool
    ) -> tuple[ReportLine, ...]:
        return cls._lines(
            connection.execute(
                """
                SELECT id, paid_on, name, amount_minor, 1, 0 FROM expense
                WHERE paid_on BETWEEN ? AND ? AND is_shipping = ? ORDER BY paid_on, id
                """,
                (*dates, shipping),
            )
        )
