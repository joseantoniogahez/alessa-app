import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

APPLICATION_ID = 0x414C5353

MIGRATIONS = (
    (
        """
        CREATE TABLE product (
            id TEXT PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            name_key TEXT NOT NULL UNIQUE,
            cash_minor INTEGER NOT NULL CHECK (cash_minor >= 0),
            installments_minor INTEGER NOT NULL CHECK (installments_minor >= 0),
            active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        ) STRICT
        """,
        """
        CREATE TABLE customer (
            id TEXT PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            phone TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        ) STRICT
        """,
        """
        CREATE TABLE inventory_lot (
            id TEXT PRIMARY KEY NOT NULL,
            product_id TEXT NOT NULL REFERENCES product(id),
            stocked_on TEXT NOT NULL,
            recorded_at TEXT NOT NULL,
            quantity_received INTEGER NOT NULL CHECK (quantity_received > 0),
            quantity_applied_to_shortage INTEGER NOT NULL DEFAULT 0
                CHECK (quantity_applied_to_shortage BETWEEN 0 AND quantity_received),
            unit_cost_minor INTEGER NOT NULL CHECK (unit_cost_minor >= 0),
            UNIQUE (product_id, id)
        ) STRICT
        """,
        """
        CREATE TABLE inventory_movement (
            id TEXT PRIMARY KEY NOT NULL,
            product_id TEXT NOT NULL REFERENCES product(id),
            lot_id TEXT,
            kind TEXT NOT NULL CHECK (kind IN ('opening', 'purchase', 'sale', 'adjustment')),
            quantity_delta INTEGER NOT NULL CHECK (quantity_delta <> 0),
            occurred_on TEXT NOT NULL,
            recorded_at TEXT NOT NULL,
            CHECK (kind <> 'opening' OR (quantity_delta > 0 AND lot_id IS NOT NULL)),
            FOREIGN KEY (product_id, lot_id) REFERENCES inventory_lot(product_id, id)
        ) STRICT
        """,
        "CREATE INDEX inventory_lot_fifo ON inventory_lot(product_id, stocked_on, recorded_at, id)",
        "CREATE INDEX inventory_movement_product ON inventory_movement(product_id, occurred_on, recorded_at, id)",
        "CREATE UNIQUE INDEX inventory_opening_product ON inventory_movement(product_id) WHERE kind = 'opening'",
    ),
    (
        """
        CREATE TABLE purchase (
            id TEXT PRIMARY KEY NOT NULL,
            supplier TEXT,
            created_on TEXT NOT NULL,
            received_on TEXT,
            paid_on TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            CHECK (
                (status = 'paid' AND received_on IS NOT NULL AND paid_on IS NOT NULL)
                OR (status = 'pending_confirmation' AND received_on IS NULL AND paid_on IS NULL)
            )
        ) STRICT
        """,
        """
        CREATE TABLE purchase_line (
            id TEXT PRIMARY KEY NOT NULL,
            purchase_id TEXT NOT NULL REFERENCES purchase(id),
            product_id TEXT NOT NULL REFERENCES product(id),
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            unit_cost_minor INTEGER NOT NULL CHECK (unit_cost_minor >= 0)
        ) STRICT
        """,
        """
        ALTER TABLE inventory_lot ADD COLUMN purchase_line_id TEXT REFERENCES purchase_line(id)
        """,
        "CREATE UNIQUE INDEX inventory_lot_purchase_line ON inventory_lot(purchase_line_id)",
        "CREATE INDEX purchase_paid_on ON purchase(paid_on)",
        "CREATE INDEX purchase_line_purchase ON purchase_line(purchase_id)",
        """
        CREATE TABLE expense (
            id TEXT PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
            incurred_on TEXT NOT NULL,
            paid_on TEXT NOT NULL,
            is_shipping INTEGER NOT NULL CHECK (is_shipping IN (0, 1)),
            purchase_id TEXT REFERENCES purchase(id),
            CHECK (purchase_id IS NULL OR is_shipping = 1)
        ) STRICT
        """,
        "CREATE INDEX expense_paid_on ON expense(paid_on)",
        "CREATE UNIQUE INDEX expense_purchase ON expense(purchase_id)",
        """
        CREATE TABLE operation_receipt (
            id TEXT PRIMARY KEY NOT NULL,
            kind TEXT NOT NULL,
            result_id TEXT NOT NULL
        ) STRICT
        """,
    ),
    (
        """
        CREATE TABLE sale (
            id TEXT PRIMARY KEY NOT NULL,
            customer_id TEXT NOT NULL REFERENCES customer(id),
            sold_on TEXT NOT NULL,
            mode TEXT NOT NULL CHECK (mode IN ('cash', 'installments')),
            original_total_minor INTEGER NOT NULL CHECK (original_total_minor >= 0),
            total_minor INTEGER NOT NULL CHECK (total_minor >= 0),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        ) STRICT
        """,
        "CREATE INDEX sale_sold_on ON sale(sold_on)",
        """
        CREATE TABLE sale_line (
            id TEXT PRIMARY KEY NOT NULL,
            sale_id TEXT NOT NULL REFERENCES sale(id),
            product_id TEXT NOT NULL REFERENCES product(id),
            position INTEGER NOT NULL CHECK (position >= 0),
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            unit_price_minor INTEGER NOT NULL CHECK (unit_price_minor >= 0),
            UNIQUE (sale_id, position)
        ) STRICT
        """,
        "ALTER TABLE purchase ADD COLUMN source_sale_id TEXT REFERENCES sale(id)",
        "CREATE UNIQUE INDEX purchase_source_sale ON purchase(source_sale_id)",
        "ALTER TABLE purchase_line ADD COLUMN source_sale_line_id TEXT REFERENCES sale_line(id)",
        "CREATE UNIQUE INDEX purchase_line_source_sale ON purchase_line(source_sale_line_id)",
        "ALTER TABLE inventory_movement ADD COLUMN sale_line_id TEXT REFERENCES sale_line(id)",
        "CREATE UNIQUE INDEX inventory_movement_sale_line ON inventory_movement(sale_line_id)",
        """
        CREATE TABLE sale_cost_allocation (
            id TEXT PRIMARY KEY NOT NULL,
            sale_line_id TEXT NOT NULL REFERENCES sale_line(id),
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            unit_cost_minor INTEGER NOT NULL CHECK (unit_cost_minor >= 0),
            lot_id TEXT REFERENCES inventory_lot(id),
            provisional_line_id TEXT REFERENCES purchase_line(id),
            CHECK ((lot_id IS NULL) <> (provisional_line_id IS NULL)),
            UNIQUE (sale_line_id, lot_id),
            UNIQUE (provisional_line_id)
        ) STRICT
        """,
        "CREATE INDEX sale_cost_allocation_lot ON sale_cost_allocation(lot_id)",
        """
        CREATE TABLE payment (
            id TEXT PRIMARY KEY NOT NULL,
            sale_id TEXT NOT NULL REFERENCES sale(id),
            kind TEXT NOT NULL CHECK (kind IN ('initial', 'payment')),
            amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
            received_on TEXT NOT NULL,
            created_at TEXT NOT NULL
        ) STRICT
        """,
        "CREATE UNIQUE INDEX payment_initial ON payment(sale_id) WHERE kind = 'initial'",
        "CREATE INDEX payment_sale ON payment(sale_id)",
        """
        CREATE TABLE receivable_schedule (
            id TEXT PRIMARY KEY NOT NULL,
            sale_id TEXT NOT NULL REFERENCES sale(id),
            due_on TEXT NOT NULL,
            expected_minor INTEGER CHECK (expected_minor >= 0),
            created_at TEXT NOT NULL,
            superseded_at TEXT
        ) STRICT
        """,
        "CREATE UNIQUE INDEX receivable_active_sale ON receivable_schedule(sale_id) WHERE superseded_at IS NULL",
    ),
    (
        """
        CREATE TABLE payment_correction (
            id TEXT PRIMARY KEY NOT NULL,
            payment_id TEXT NOT NULL REFERENCES payment(id),
            revision INTEGER NOT NULL CHECK (revision > 0),
            amount_minor INTEGER NOT NULL CHECK (amount_minor >= 0),
            received_on TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE (payment_id, revision)
        ) STRICT
        """,
        """
        CREATE VIEW effective_payment AS
        SELECT p.id, p.sale_id, p.kind, p.created_at,
               COALESCE(c.amount_minor, p.amount_minor) AS amount_minor,
               COALESCE(c.received_on, p.received_on) AS received_on,
               COALESCE(c.revision, 0) AS revision
        FROM payment AS p
        LEFT JOIN payment_correction AS c ON c.payment_id = p.id AND c.revision = (
            SELECT MAX(revision) FROM payment_correction WHERE payment_id = p.id
        )
        """,
        """
        CREATE TABLE sale_adjustment (
            id TEXT PRIMARY KEY NOT NULL,
            sale_id TEXT NOT NULL REFERENCES sale(id),
            previous_total_minor INTEGER NOT NULL CHECK (previous_total_minor >= 0),
            new_total_minor INTEGER NOT NULL CHECK (new_total_minor >= 0),
            reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
            created_at TEXT NOT NULL,
            previous_mode TEXT NOT NULL CHECK (previous_mode IN ('cash', 'installments')),
            new_mode TEXT NOT NULL CHECK (new_mode IN ('cash', 'installments'))
        ) STRICT
        """,
        "CREATE INDEX sale_adjustment_sale ON sale_adjustment(sale_id)",
        "CREATE INDEX receivable_schedule_sale ON receivable_schedule(sale_id)",
    ),
)


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        app_id = connection.execute("PRAGMA application_id").fetchone()[0]
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if app_id != APPLICATION_ID:
            has_objects = connection.execute("SELECT 1 FROM sqlite_schema LIMIT 1").fetchone() is not None
            if app_id or version or has_objects:
                raise ValueError("El archivo local no es una base de datos de Alessa.")
            connection.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        if version > len(MIGRATIONS):
            raise ValueError("Actualiza Alessa para abrir esta base de datos.")
        for next_version, migration in enumerate(MIGRATIONS[version:], start=version + 1):
            for statement in migration:
                connection.execute(statement)
            connection.execute(f"PRAGMA user_version = {next_version}")


def record_operation(path: Path, key: str, kind: str, save: Callable[[sqlite3.Connection], str]) -> str:
    with closing(connect(path)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        receipt = connection.execute("SELECT kind, result_id FROM operation_receipt WHERE id = ?", (key,)).fetchone()
        if receipt is not None:
            if receipt["kind"] != kind:
                raise ValueError("Esta operación ya se usó para otro registro.")
            return str(receipt["result_id"])
        result = save(connection)
        connection.execute("INSERT INTO operation_receipt VALUES (?, ?, ?)", (key, kind, result))
    return result
