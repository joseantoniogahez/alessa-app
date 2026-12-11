import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from alessa.catalog import Catalog
from alessa.database import APPLICATION_ID, MIGRATIONS, connect
from alessa.domain.catalog import CustomerDetails, ProductDetails
from alessa.domain.finance.balances import SaleBalance
from alessa.domain.sales import SaleDraft, SaleLine
from alessa.sales import CollectionDate, Sales

SALE_DAY = date(2026, 11, 29)
NOVEMBER = date(2026, 11, 30)
DECEMBER = date(2026, 12, 1)
NEXT = CollectionDate(date(2026, 12, 12), 5_000)
NOW = datetime(2026, 12, 5, 16, tzinfo=UTC)


def open_sale(path: Path, paid: int = 20_000) -> tuple[Sales, str]:
    catalog = Catalog(path, lambda: NOW)
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    product = catalog.add_product(ProductDetails("Perfume", 50_000, 60_000))
    sales = Sales(path, lambda: NOW)
    draft = SaleDraft(customer, SALE_DAY, "cash", (SaleLine(product, 1, 50_000),), paid, NOVEMBER, SALE_DAY)
    return sales, sales.add_sale("sale", draft)


def test_migration_preserves_v3_sales_payments_and_schedules(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    timestamp = NOW.isoformat()
    with closing(connect(path)) as connection, connection:
        for migration in MIGRATIONS[:3]:
            for statement in migration:
                connection.execute(statement)
        connection.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        connection.execute("PRAGMA user_version = 3")
        connection.execute("INSERT INTO customer VALUES ('c', 'Cliente ficticio', NULL, NULL, ?, ?)", (timestamp,) * 2)
        connection.execute(
            "INSERT INTO sale VALUES ('s', 'c', '2026-11-29', 'cash', 50000, 50000, ?, ?)", (timestamp,) * 2
        )
        connection.execute("INSERT INTO payment VALUES ('p', 's', 'initial', 20000, '2026-11-30', ?)", (timestamp,))
        connection.execute(
            "INSERT INTO receivable_schedule VALUES ('d', 's', '2026-12-12', 5000, ?, NULL)", (timestamp,)
        )

    detail = Sales(path).detail("s")
    assert detail.balance == SaleBalance(50_000, 20_000)
    assert detail.payments[0].effective.received_on == NOVEMBER
    assert detail.next_collection == NEXT
    with closing(connect(path)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_partial_payment_and_reprogramming_keep_previous_dates(tmp_path: Path) -> None:
    sales, sale_id = open_sale(tmp_path / "alessa.sqlite3", paid=0)
    with pytest.raises(ValueError, match="Cambia la fecha de cobro"):
        sales.reschedule("schedule", sale_id, CollectionDate(SALE_DAY))
    assert len(sales.detail(sale_id).schedule) == 1
    sales.reschedule("schedule", sale_id, CollectionDate(NOVEMBER, 3_000))
    with pytest.raises(ValueError, match="nueva fecha"):
        sales.add_payment("partial", sale_id, 10_000, NOVEMBER)
    assert sales.detail(sale_id).payments == ()
    payment = sales.add_payment("partial", sale_id, 10_000, NOVEMBER, NEXT)
    assert sales.add_payment("partial", sale_id, 10_000, NOVEMBER, NEXT) == payment
    partial = sales.detail(sale_id)
    assert partial.balance == SaleBalance(50_000, 10_000)
    assert partial.next_collection == NEXT
    assert [entry.target.due_on for entry in partial.schedule] == [SALE_DAY, NOVEMBER, NEXT.due_on]
    assert [entry.superseded_at for entry in partial.schedule] == [NOW, NOW, None]
    with pytest.raises(ValueError, match="supera el saldo"):
        sales.add_payment("settle", sale_id, 40_001, DECEMBER)
    sales.add_payment("settle", sale_id, 40_000, DECEMBER)
    assert sales.detail(sale_id).balance.is_settled
    assert sales.detail(sale_id).next_collection is None
    with pytest.raises(ValueError, match="liquidada"):
        sales.reschedule("too late", sale_id, NEXT)


def test_correction_is_a_revision_and_unblocks_price_reduction(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    sales, sale_id = open_sale(path)
    (payment,) = sales.detail(sale_id).payments
    with pytest.raises(ValueError, match="menor que lo cobrado"):
        sales.adjust_total("reduction", sale_id, 15_000, "Descuento")
    with pytest.raises(ValueError, match="supera el saldo"):
        sales.correct_payment("too much", sale_id, payment.id, 50_001, NOVEMBER)
    with pytest.raises(ValueError, match="importe o la fecha"):
        sales.correct_payment("unchanged", sale_id, payment.id, 20_000, NOVEMBER)
    sales.correct_payment("revision-1", sale_id, payment.id, 15_000, NOVEMBER)
    revision = sales.correct_payment("revision-2", sale_id, payment.id, 10_000, DECEMBER)
    assert sales.correct_payment("revision-2", sale_id, payment.id, 10_000, DECEMBER) == revision
    corrected = Sales(path).detail(sale_id)
    assert corrected.balance == SaleBalance(50_000, 10_000)
    assert corrected.next_collection == CollectionDate(SALE_DAY)
    (history,) = corrected.payments
    assert [entry.amount_minor for entry in (history.original, *history.corrections)] == [20_000, 15_000, 10_000]
    assert history.original.received_on == NOVEMBER
    assert history.effective.received_on == DECEMBER
    with closing(connect(path)) as connection:
        effective = connection.execute("SELECT amount_minor, received_on FROM effective_payment").fetchall()
        assert [tuple(row) for row in effective] == [(10_000, DECEMBER.isoformat())]
    sales.adjust_total("reduction", sale_id, 15_000, "Descuento")
    assert sales.detail(sale_id).balance.outstanding_minor == 5_000


def test_adjustment_reopens_settled_sale_and_keeps_original_sale_cost(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    sales, sale_id = open_sale(path)
    sales.adjust_total("convert", sale_id, 60_000, "Demora", convert_to_installments=True)
    assert sales.detail(sale_id).balance.outstanding_minor == 40_000
    sales.adjust_total("close", sale_id, 20_000, "Descuento")
    assert sales.detail(sale_id).next_collection is None
    with pytest.raises(ValueError, match="nueva fecha"):
        sales.adjust_total("reopen", sale_id, 30_000, "Nuevo acuerdo")
    assert len(sales.detail(sale_id).adjustments) == 2
    sales.adjust_total("reopen", sale_id, 30_000, "Nuevo acuerdo", target=NEXT)
    reopened = Sales(path).detail(sale_id)
    assert reopened.balance == SaleBalance(30_000, 20_000)
    assert reopened.original_total_minor == 50_000
    assert reopened.next_collection == NEXT
    assert reopened.mode == "installments"
    assert [(item.previous_mode, item.new_mode) for item in reopened.adjustments] == [
        ("cash", "installments"),
        ("installments", "installments"),
        ("installments", "installments"),
    ]
    with closing(connect(path)) as connection:
        assert connection.execute("SELECT unit_price_minor FROM sale_line").fetchone()[0] == 50_000
        assert connection.execute("SELECT cost_unknown FROM sale_cost_allocation").fetchone()[0] == 1
        assert reopened.costs[0].unit_cost_minor is None
    assert [item.delta_minor for item in reopened.adjustments] == [10_000, -40_000, 10_000]


def test_correction_can_reopen_or_close_a_sale_and_preserves_payment_history(tmp_path: Path) -> None:
    sales, sale_id = open_sale(tmp_path / "alessa.sqlite3", paid=50_000)
    (payment,) = sales.detail(sale_id).payments
    with pytest.raises(ValueError, match="nueva fecha"):
        sales.correct_payment("reopen", sale_id, payment.id, 0, NOVEMBER)
    assert sales.detail(sale_id).payments[0].corrections == ()
    sales.correct_payment("reopen", sale_id, payment.id, 0, NOVEMBER, NEXT)
    assert sales.detail(sale_id).balance.outstanding_minor == 50_000
    assert sales.detail(sale_id).next_collection == NEXT
    sales.correct_payment("close again", sale_id, payment.id, 50_000, DECEMBER)
    assert sales.detail(sale_id).balance.is_settled
    assert sales.detail(sale_id).next_collection is None


def test_concurrent_payments_cannot_both_spend_the_same_balance(tmp_path: Path) -> None:
    sales, sale_id = open_sale(tmp_path / "alessa.sqlite3")

    def collect(key: str) -> bool:
        try:
            sales.add_payment(key, sale_id, 30_000, DECEMBER)
        except ValueError as error:
            assert "supera el saldo" in str(error)
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(collect, ("first", "second"))) == [False, True]
    assert sales.detail(sale_id).balance.is_settled
    assert len(sales.detail(sale_id).payments) == 2


def test_schedule_write_failure_rolls_back_payment_and_keeps_previous_date(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    sales, sale_id = open_sale(path)
    with closing(connect(path)) as connection, connection:
        connection.execute(
            "CREATE TRIGGER fail_due BEFORE INSERT ON receivable_schedule BEGIN SELECT RAISE(ABORT, 'rollback'); END"
        )
    with pytest.raises(sqlite3.IntegrityError, match="rollback"):
        sales.add_payment("pay", sale_id, 10_000, DECEMBER, NEXT)
    detail = Sales(path).detail(sale_id)
    assert detail.balance.outstanding_minor == 30_000
    assert len(detail.payments) == 1
    assert detail.next_collection == CollectionDate(SALE_DAY)
    with closing(connect(path)) as connection, connection:
        connection.execute("DROP TRIGGER fail_due")
    sales.add_payment("pay", sale_id, 10_000, DECEMBER, NEXT)
    assert sales.detail(sale_id).next_collection == NEXT
