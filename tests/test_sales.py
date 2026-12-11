import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from alessa.catalog import Catalog
from alessa.database import APPLICATION_ID, MIGRATIONS, connect
from alessa.domain.catalog import CustomerDetails, OpeningStock, ProductDetails
from alessa.domain.purchases import PurchaseDates, PurchaseLine
from alessa.domain.sales import SaleDraft, SaleLine, SaleMode
from alessa.purchases import Purchases
from alessa.sales import Sales

TODAY = date(2026, 12, 5)
LATER = date(2026, 12, 12)
NOW = datetime(2026, 12, 5, 16, tzinfo=UTC)


def test_sales_migration_preserves_existing_purchase_and_its_stock(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    stamp = NOW.isoformat()
    with closing(connect(path)) as connection, connection:
        for migration in MIGRATIONS[:2]:
            for statement in migration:
                connection.execute(statement)
        connection.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        connection.execute("PRAGMA user_version = 2")
        connection.execute(
            "INSERT INTO product VALUES ('p', 'Producto', 'producto', 15000, 18000, 1, ?, ?)", (stamp, stamp)
        )
        connection.execute(
            "INSERT INTO purchase VALUES ('paid', NULL, '2026-12-05', '2026-12-05', '2026-12-05', 'paid', ?, ?)",
            (stamp, stamp),
        )
        connection.execute("INSERT INTO purchase_line VALUES ('line', 'paid', 'p', 1, 11000)")
        connection.execute(
            "INSERT INTO inventory_lot VALUES ('lot', 'p', '2026-12-05', ?, 1, 0, 11000, 'line')", (stamp,)
        )
        connection.execute(
            "INSERT INTO inventory_movement VALUES ('move', 'p', 'lot', 'purchase', 1, '2026-12-05', ?)", (stamp,)
        )
    sales = Sales(path)
    assert sales.sales() == []
    assert Purchases(path).purchases()[0].lines[0].details.unit_cost_minor == 11_000
    assert Catalog(path).products()[0].available == 1
    with closing(connect(path)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_sale_allocates_fifo_in_capture_order_and_preserves_edited_prices(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path, lambda: NOW)
    product = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000), OpeningStock(2, 10_000))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    purchases = Purchases(path, lambda: NOW)
    purchases.add_purchase("earlier", PurchaseDates(date(2026, 12, 4), TODAY), [PurchaseLine(product, 2, 8_000)])
    draft = SaleDraft(
        customer,
        TODAY,
        "cash",
        (SaleLine.from_input(product, "1", "140"), SaleLine(product, 2, 15_000)),
        44_000,
        TODAY,
    )
    sales = Sales(path, lambda: NOW)
    sale_id = sales.add_sale("sale", draft)
    assert Sales(path).sales(sale_id)[0].total_minor == 44_000
    assert catalog.products()[0].available == 1
    assert catalog.products()[0].details.cash_minor == 15_000
    with closing(connect(path)) as connection:
        rows = connection.execute(
            """
            SELECT l.position, a.quantity, a.unit_cost_minor FROM effective_sale_cost AS a
            JOIN sale_line AS l ON l.id = a.sale_line_id ORDER BY l.position, a.unit_cost_minor
            """
        ).fetchall()
        assert [tuple(row) for row in rows] == [(0, 1, 8_000), (1, 1, 8_000), (1, 1, 10_000)]
        assert sum(row["quantity"] * row["unit_cost_minor"] for row in rows) == 26_000
        assert connection.execute("SELECT amount_minor FROM payment").fetchone()[0] == 44_000
        assert connection.execute("SELECT COUNT(*) FROM receivable_schedule").fetchone()[0] == 0
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_shortage_confirmation_updates_sale_cost_and_releases_other_lot(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path, lambda: NOW)
    product = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000), OpeningStock(1, 9_000))
    other = catalog.add_product(ProductDetails("Muestra", 2_000, 2_500))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    sales = Sales(path, lambda: NOW)
    purchases = Purchases(path, lambda: NOW)
    draft = SaleDraft(customer, TODAY, "cash", (SaleLine(product, 2, 15_000), SaleLine(other, 1, 2_000)), 0, TODAY)
    sale_id = sales.add_sale("shortage", draft)
    assert sales.sales(sale_id)[0].shortages == (("Muestra", 1), ("Perfume", 1))
    assert [(item.available, item.shortage) for item in catalog.products()] == [(0, 1), (0, 1)]
    (pending,) = purchases.purchases()
    assert pending.dates is None
    assert [line.prior_unit_cost_minor for line in pending.lines] == [None, None]
    assert [line.pending_quantity for line in pending.lines] == [1, 1]
    purchases.add_purchase("regular", PurchaseDates(TODAY, TODAY), [PurchaseLine(product, 1, 11_000)])
    assert purchases.purchases()[0].dates is None
    assert catalog.products()[1].stock == 0
    purchases.confirm_purchase(
        "confirm",
        pending.id,
        PurchaseDates(TODAY, TODAY),
        {pending.lines[0].id: 12_000, pending.lines[1].id: 1_000},
    )
    assert catalog.products()[1].available == 1
    next_sale = SaleDraft(customer, TODAY, "cash", (SaleLine(product, 1, 15_000),), 0, TODAY)
    next_id = sales.add_sale("next", next_sale)
    assert sales.sales(next_id)[0].shortages == ()
    assert len(purchases.purchases()) == 2
    with closing(connect(path)) as connection:
        sql = """
            SELECT SUM(a.quantity * a.unit_cost_minor) FROM effective_sale_cost AS a
            JOIN sale_line AS l ON l.id = a.sale_line_id WHERE l.sale_id = ? AND l.product_id = ?
        """
        assert connection.execute(sql, (sale_id, product)).fetchone()[0] == 21_000
        assert connection.execute(sql, (next_id, product)).fetchone()[0] == 11_000
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.mark.parametrize(
    ("mode", "paid", "chosen", "due", "payment"),
    [
        ("cash", 0, None, TODAY, None),
        ("cash", 2_000, LATER, LATER, 2_000),
        ("installments", 0, LATER, LATER, 0),
        ("installments", 15_000, LATER, None, 15_000),
    ],
)
def test_initial_payment_and_due_date(
    tmp_path: Path, mode: SaleMode, paid: int, chosen: date | None, due: date | None, payment: int | None
) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    product = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    expected = 9_000 if mode == "installments" else None
    sales = Sales(path, lambda: NOW)
    sales.add_sale(
        "sale", SaleDraft(customer, TODAY, mode, (SaleLine(product, 1, 15_000),), paid, TODAY, chosen, expected)
    )
    with closing(connect(path)) as connection:
        row = connection.execute("SELECT amount_minor, received_on FROM payment").fetchone()
        assert (tuple(row) if row else None) == ((payment, TODAY.isoformat()) if payment is not None else None)
        row = connection.execute("SELECT due_on, expected_minor FROM receivable_schedule").fetchone()
        assert (tuple(row) if row else None) == ((due.isoformat(), expected) if due is not None else None)


def test_rejects_missing_installment_date_and_payment_over_sale_total() -> None:
    line = SaleLine("product", 1, 15_000)
    with pytest.raises(ValueError, match="próximo abono"):
        SaleDraft("customer", TODAY, "installments", (line,), 0, TODAY)
    with pytest.raises(ValueError, match="pago inicial"):
        SaleDraft("customer", TODAY, "cash", (line,), 15_001, TODAY)


def test_sale_late_rollback_can_retry_concurrently_with_same_key(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    product = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    sales = Sales(path)
    purchases = Purchases(path)
    draft = SaleDraft(customer, TODAY, "installments", (SaleLine(product, 2, 15_000),), 0, TODAY, LATER)
    with closing(connect(path)) as connection, connection:
        connection.execute(
            """
            CREATE TRIGGER fail_due BEFORE INSERT ON receivable_schedule
            BEGIN SELECT RAISE(ABORT, 'test rollback'); END
            """
        )
    with pytest.raises(sqlite3.IntegrityError, match="test rollback"):
        sales.add_sale("save", draft)
    assert sales.sales() == purchases.purchases() == catalog.movements(product) == []
    with closing(connect(path)) as connection, connection:
        assert connection.execute("SELECT COUNT(*) FROM payment").fetchone()[0] == 0
        connection.execute("DROP TRIGGER fail_due")
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(sales.add_sale, "save", draft)
        second = pool.submit(sales.add_sale, "save", draft)
        assert first.result() == second.result()
    assert len(sales.sales()) == len(purchases.purchases()) == len(catalog.movements(product)) == 1


def test_concurrent_sales_allocate_the_last_unit_only_once(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path, lambda: NOW)
    product = catalog.add_product(ProductDetails("Perfume", 15_000, 18_000), OpeningStock(1, 9_000))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    sales = Sales(path)
    draft = SaleDraft(customer, TODAY, "cash", (SaleLine(product, 1, 15_000),), 15_000, TODAY)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(sales.add_sale, "first", draft)
        second = pool.submit(sales.add_sale, "second", draft)
        assert first.result() != second.result()

    assert sorted(sale.shortages for sale in sales.sales()) == [(), (("Perfume", 1),)]
    assert catalog.products()[0].stock == -1
    with closing(connect(path)) as connection:
        costs = connection.execute("SELECT unit_cost_minor FROM effective_sale_cost ORDER BY unit_cost_minor")
        assert [row[0] for row in costs] == [None, 9_000]
