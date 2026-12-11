import sqlite3
from datetime import date
from uuid import uuid4

from alessa.domain.catalog import SQLITE_MAX_INTEGER
from alessa.domain.sales import FifoLot


def registered_stock(connection: sqlite3.Connection, product_id: str) -> int:
    return sum(
        row[0]
        for row in connection.execute(
            "SELECT quantity_delta FROM inventory_movement WHERE product_id = ?", (product_id,)
        )
    )


def lot_remainders(connection: sqlite3.Connection, product_id: str) -> list[sqlite3.Row]:
    return connection.execute(
        """
        WITH claims AS (
            SELECT a.lot_id, SUM(a.quantity) AS quantity
            FROM effective_sale_cost AS a
            WHERE a.product_id = ? AND a.lot_id IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM sale_cancellation AS sc WHERE sc.sale_id = a.sale_id)
            GROUP BY a.lot_id
        )
        SELECT l.id, l.stocked_on, l.unit_cost_minor, l.purchase_line_id,
               l.quantity_received - COALESCE(claims.quantity, 0) AS remaining
        FROM inventory_lot AS l
        LEFT JOIN claims ON claims.lot_id = l.id
        LEFT JOIN purchase_line AS pl ON pl.id = l.purchase_line_id
        WHERE l.product_id = ?
          AND NOT EXISTS (SELECT 1 FROM cancelled_purchase AS cp WHERE cp.purchase_id = pl.purchase_id)
        ORDER BY l.stocked_on, l.recorded_at, l.id
        """,
        (product_id, product_id),
    ).fetchall()


def stock_reservations(connection: sqlite3.Connection, product_id: str) -> list[tuple[sqlite3.Row, int]]:
    pending = sum(
        row[0]
        for row in connection.execute(
            """
            SELECT a.quantity FROM effective_sale_cost AS a WHERE a.product_id = ? AND a.lot_id IS NULL
              AND NOT EXISTS (SELECT 1 FROM sale_cancellation AS sc WHERE sc.sale_id = a.sale_id)
            """,
            (product_id,),
        )
    )
    reservations = []
    for lot in lot_remainders(connection, product_id):
        reserved = min(pending, lot["remaining"])
        reservations.append((lot, reserved))
        pending -= reserved
    return reservations


def available_lots(connection: sqlite3.Connection, product_id: str, sold_on: date) -> list[FifoLot]:
    return [
        FifoLot(lot["id"], lot["remaining"] - reserved, lot["unit_cost_minor"])
        for lot, reserved in stock_reservations(connection, product_id)
        if lot["stocked_on"] <= sold_on.isoformat() and lot["remaining"] > reserved
    ]


def record_shortage_use(connection: sqlite3.Connection, product_ids: set[str], timestamp: str) -> None:
    for product_id in product_ids:
        connection.executemany(
            "INSERT INTO inventory_shortage_use VALUES (?, ?) ON CONFLICT(lot_id) DO NOTHING",
            [(lot["id"], timestamp) for lot, reserved in stock_reservations(connection, product_id) if reserved],
        )


def reverse_movements(
    connection: sqlite3.Connection,
    movements: list[sqlite3.Row],
    occurred_on: date,
    timestamp: str,
    *,
    cancelled_sale_id: str | None = None,
    purchase_event_id: str | None = None,
    restoring: bool = False,
) -> set[str]:
    sign = 1 if restoring else -1
    changes: dict[str, int] = {}
    for movement in movements:
        product_id = movement["product_id"]
        changes[product_id] = changes.get(product_id, 0) + sign * movement["quantity_delta"]
    for product_id, delta in changes.items():
        if abs(registered_stock(connection, product_id) + delta) > SQLITE_MAX_INTEGER:
            raise ValueError("La reversión supera el límite de existencias del producto.")

    for movement in movements:
        movement_id = str(uuid4())
        connection.execute(
            """
            INSERT INTO inventory_movement (id, product_id, kind, quantity_delta, occurred_on, recorded_at)
            VALUES (?, ?, 'adjustment', ?, ?, ?)
            """,
            (
                movement_id,
                movement["product_id"],
                sign * movement["quantity_delta"],
                occurred_on.isoformat(),
                timestamp,
            ),
        )
        connection.execute(
            "INSERT INTO inventory_movement_reversal VALUES (?, ?, ?, ?)",
            (movement_id, movement["id"], cancelled_sale_id, purchase_event_id),
        )
    return set(changes)
