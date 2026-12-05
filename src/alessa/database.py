import sqlite3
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
