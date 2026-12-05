import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from alessa.catalog import Catalog
from alessa.database import APPLICATION_ID, MIGRATIONS, connect
from alessa.domain.catalog import SQLITE_MAX_INTEGER, OpeningStock, ProductDetails
from alessa.domain.purchases import Expense, PurchaseDates, PurchaseLine
from alessa.purchases import Purchases

RECEIVED = date(2026, 12, 4)
PAID = date(2026, 12, 5)
DATES = PurchaseDates(RECEIVED, PAID)
STAMP = "2026-12-04T16:00:00+00:00"


def test_migrates_opening_lot_and_adds_paid_purchase_with_separate_shipping(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    with closing(connect(path)) as connection, connection:
        for statement in MIGRATIONS[0]:
            connection.execute(statement)
        connection.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        connection.execute("PRAGMA user_version = 1")
        connection.execute(
            "INSERT INTO product VALUES ('perfume', 'Perfume', 'perfume', 15000, 18000, 1, ?, ?)", (STAMP, STAMP)
        )
        connection.execute(
            "INSERT INTO inventory_lot VALUES ('opening', 'perfume', ?, ?, 2, 0, 8000)", (RECEIVED.isoformat(), STAMP)
        )
        connection.execute(
            "INSERT INTO inventory_movement VALUES ('opening', 'perfume', 'opening', 'opening', 2, ?, ?)",
            (RECEIVED.isoformat(), STAMP),
        )
    purchases = Purchases(path, lambda: datetime(2026, 12, 5, 16, tzinfo=UTC))
    purchase_id = purchases.add_purchase(
        "new", DATES, [PurchaseLine.from_input("perfume", "2", "100"), PurchaseLine("perfume", 1, 11_000)], 3_000
    )
    purchases.add_expense("other", Expense("Empaque", 2_000, RECEIVED, PAID))
    purchases.add_expense("delivery", Expense("Mensajería", 500, PAID, PAID, True))
    reopened = Purchases(path)
    (purchase,) = reopened.purchases()
    assert purchase.dates == DATES
    assert purchase.created_on == PAID
    assert sum(line.details.quantity * line.details.unit_cost_minor for line in purchase.lines) == 31_000
    assert set(reopened.expenses()) == {
        Expense("Empaque", 2_000, RECEIVED, PAID),
        Expense("Envío", 3_000, RECEIVED, PAID, True, purchase_id),
        Expense("Mensajería", 500, PAID, PAID, True),
    }
    assert Catalog(path).products()[0].available == 5
    with closing(connect(path)) as connection:
        lots = connection.execute(
            "SELECT quantity_received, unit_cost_minor, purchase_line_id FROM inventory_lot ORDER BY unit_cost_minor"
        ).fetchall()
        assert [tuple(lot) for lot in lots] == [
            (2, 8_000, None),
            (2, 10_000, purchase.lines[0].id),
            (
                1,
                11_000,
                purchase.lines[1].id,
            ),
        ]
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_regular_purchase_and_provisional_confirmation_are_independent(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    purchases = Purchases(path)
    product_id = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000))
    with closing(connect(path)) as connection, connection:
        connection.execute(
            """
            INSERT INTO inventory_movement (id, product_id, kind, quantity_delta, occurred_on, recorded_at)
            VALUES ('sale', ?, 'sale', -1, ?, ?)
            """,
            (product_id, RECEIVED.isoformat(), STAMP),
        )
        connection.execute(
            """
            INSERT INTO purchase (id, created_on, status, created_at, updated_at)
            VALUES ('pending', ?, 'pending_confirmation', ?, ?)
            """,
            (RECEIVED.isoformat(), STAMP, STAMP),
        )
        connection.execute(
            """
            INSERT INTO purchase_line (id, purchase_id, product_id, quantity, unit_cost_minor)
            VALUES ('estimated', 'pending', ?, 1, 15000)
            """,
            (product_id,),
        )

    assert purchases.purchases()[0].lines[0].details.unit_cost_minor == 15_000
    assert catalog.products()[0].shortage == 1
    assert purchases.expenses() == []
    with pytest.raises(ValueError, match="compra pagada"):
        purchases.add_expense("early", Expense("Envío", 1_000, PAID, PAID, True, "pending"))
    purchases.add_purchase("regular", DATES, [PurchaseLine(product_id, 1, 11_000)])
    assert catalog.products()[0].stock == 0
    assert purchases.purchases()[0].dates is None
    with pytest.raises(ValueError, match="cada partida"):
        purchases.confirm_purchase("confirm", "pending", DATES, {})
    assert purchases.purchases()[0].dates is None
    assert purchases.confirm_purchase("confirm", "pending", DATES, {"estimated": 12_000}) == "pending"
    assert purchases.confirm_purchase("confirm", "pending", DATES, {"estimated": 12_000}) == "pending"
    with pytest.raises(ValueError, match="ya no"):
        purchases.confirm_purchase("separate", "pending", DATES, {"estimated": 12_000})
    assert catalog.products()[0].available == 1
    assert sum(line.details.unit_cost_minor for purchase in purchases.purchases() for line in purchase.lines) == 23_000
    assert purchases.expenses() == []
    with closing(connect(path)) as connection:
        rows = connection.execute(
            "SELECT unit_cost_minor, quantity_applied_to_shortage FROM inventory_lot ORDER BY unit_cost_minor"
        ).fetchall()
        assert [tuple(row) for row in rows] == [(11_000, 1), (12_000, 0)]


def test_purchase_rollback_and_concurrent_retry(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    purchases = Purchases(path)
    product_id = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000))
    line = PurchaseLine(product_id, 1, 8_000)
    with pytest.raises(sqlite3.IntegrityError):
        purchases.add_purchase("save", DATES, [line, PurchaseLine("absent", 1, 9_000)], 3_000)
    assert purchases.purchases() == []
    assert purchases.expenses() == []
    assert catalog.movements(product_id) == []
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(purchases.add_purchase, "save", DATES, [line], 3_000)
        second = pool.submit(purchases.add_purchase, "save", DATES, [line], 3_000)
        assert first.result() == second.result()
    assert len(purchases.purchases()) == len(purchases.expenses()) == len(catalog.movements(product_id)) == 1


def test_purchase_cannot_overflow_registered_stock(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    purchases = Purchases(path)
    product_id = catalog.add_product(
        ProductDetails("Perfume", 15_000, 18_000), OpeningStock(SQLITE_MAX_INTEGER - 1, 100)
    )
    line = PurchaseLine(product_id, 1, 100)
    with pytest.raises(ValueError, match="límite de existencias"):
        purchases.add_purchase("save", DATES, [line, line], 3_000)
    assert Catalog(path).products()[0].available == SQLITE_MAX_INTEGER - 1
    assert len(catalog.movements(product_id)) == 1
    assert purchases.purchases() == []
    assert purchases.expenses() == []
    purchases.add_purchase("save", DATES, [line])
    assert catalog.products()[0].available == SQLITE_MAX_INTEGER


@pytest.mark.parametrize(
    ("product", "units", "cost"),
    [
        ("", "1", "80"),
        ("item", "0", "80"),
        ("item", "1.5", "80"),
        ("item", "1", ""),
        ("item", "1", "-1"),
        ("item", "1", "0.001"),
    ],
)
def test_purchase_requires_a_product_positive_units_and_exact_unit_cost(product: str, units: str, cost: str) -> None:
    with pytest.raises(ValueError):
        PurchaseLine.from_input(product, units, cost)
