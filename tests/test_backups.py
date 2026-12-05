import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import pytest

from alessa.backups import Backups
from alessa.catalog import Catalog
from alessa.database import APPLICATION_ID, MIGRATIONS, connect
from alessa.domain.catalog import CustomerDetails, ProductDetails
from alessa.domain.sales import SaleDraft, SaleLine
from alessa.sales import Sales

DAY = date(2026, 12, 5)


def test_restore_recovers_sales_history_and_preserves_previous_database(tmp_path: Path) -> None:
    source = tmp_path / "source.sqlite3"
    catalog = Catalog(source)
    sales = Sales(source)
    product = catalog.add_product(ProductDetails("Perfume", 50_000, 60_000))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    sale = sales.add_sale("sale", SaleDraft(customer, DAY, "cash", (SaleLine(product, 1, 50_000),), 20_000, DAY))
    payment = sales.detail(sale).payments[0]
    sales.correct_payment("correct", sale, payment.id, 10_000, DAY)
    sales.adjust_total("adjust", sale, 60_000, "Demora", convert_to_installments=True)

    active = tmp_path / "alessa.sqlite3"
    current = Catalog(active)
    current.add_customer(CustomerDetails("Cliente posterior", "5550000000"))
    backups = Backups(active)
    # The exported file is independently readable even while the source uses WAL.
    with closing(connect(source)) as writer, writer:
        writer.execute("PRAGMA journal_mode = WAL").fetchone()
        writer.execute("PRAGMA wal_autocheckpoint = 0")
        writer.execute("UPDATE customer SET name = 'Cliente en respaldo' WHERE id = ?", (customer,))
        writer.commit()
        selected = Backups(source).export()
    prepared = backups.prepare_restore(selected)
    assert current.customers()[0].name == "Cliente posterior"
    backups.restore(prepared)

    restored = Sales(active).detail(sale)
    assert restored.customer == "Cliente en respaldo"
    assert restored.balance.outstanding_minor == 50_000
    assert restored.payments[0].original.amount_minor == 20_000
    assert restored.payments[0].effective.amount_minor == 10_000
    assert restored.adjustments[0].new_total_minor == 60_000
    assert restored.next_collection is not None
    assert Catalog(backups.previous_path).customers()[0].name == "Cliente posterior"


def test_restore_migrates_older_schema_in_a_copy(tmp_path: Path) -> None:
    legacy = tmp_path / "legacy.sqlite3"
    with closing(connect(legacy)) as connection, connection:
        for statement in MIGRATIONS[0]:
            connection.execute(statement)
        connection.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        connection.execute("PRAGMA user_version = 1")
        connection.execute(
            "INSERT INTO customer (id, name, created_at, updated_at) VALUES ('client', 'Cliente v1', ?, ?)",
            ("2026-12-05T16:00:00+00:00",) * 2,
        )
    active = tmp_path / "alessa.sqlite3"
    catalog = Catalog(active)
    backups = Backups(active)
    original = legacy.read_bytes()
    migrated = backups.prepare_restore(original)
    assert legacy.read_bytes() == original
    backups.restore(migrated)
    assert catalog.customers()[0].name == "Cliente v1"
    with closing(connect(active)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


@pytest.mark.parametrize(
    ("statement", "message"),
    [
        ("PRAGMA application_id = 0", "no es un respaldo"),
        ("PRAGMA user_version = 999", "Actualiza Alessa"),
        ("DROP TABLE sale_adjustment", "esquema"),
        (
            "INSERT INTO payment VALUES ('id', 'missing', 'initial', 0, '2026-12-05', '2026-12-05T16:00:00+00:00')",
            "referencias",
        ),
    ],
)
def test_rejects_incompatible_backup_before_touching_live_data(tmp_path: Path, statement: str, message: str) -> None:
    active = tmp_path / "alessa.sqlite3"
    catalog = Catalog(active)
    catalog.add_customer(CustomerDetails("Cliente actual", None))
    backups = Backups(active)
    candidate = tmp_path / "invalid.sqlite3"
    candidate.write_bytes(backups.export())
    with closing(sqlite3.connect(candidate)) as connection, connection:
        connection.execute(statement)
    with pytest.raises(ValueError, match=message):
        backups.prepare_restore(candidate.read_bytes())
    assert catalog.customers()[0].name == "Cliente actual"
    assert not backups.previous_path.exists()


def test_restore_failure_keeps_live_database_and_recoverable_copy(tmp_path: Path) -> None:
    class FastBackups(Backups):
        def _open_live(self, mode: str) -> sqlite3.Connection:
            connection = super()._open_live(mode)
            connection.execute("PRAGMA busy_timeout = 20")
            return connection

    active = tmp_path / "alessa.sqlite3"
    catalog = Catalog(active)
    catalog.add_customer(CustomerDetails("Cliente actual", None))
    source = tmp_path / "source.sqlite3"
    Catalog(source).add_customer(CustomerDetails("Cliente anterior", None))
    backups = FastBackups(active)
    with pytest.raises(ValueError, match="respaldo SQLite válido"):
        backups.prepare_restore(b"Contenido incorrecto")
    prepared = backups.prepare_restore(Backups(source).export())
    with closing(connect(active)) as reader, reader:
        reader.execute("BEGIN")
        reader.execute("SELECT * FROM customer").fetchall()
        with pytest.raises(sqlite3.OperationalError, match="está en uso"):
            backups.restore(prepared)
    assert catalog.customers()[0].name == "Cliente actual"
    assert Catalog(backups.previous_path).customers()[0].name == "Cliente actual"
    backups.restore(prepared)
    assert catalog.customers()[0].name == "Cliente anterior"
