import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from alessa import database
from alessa.backups import Backups
from alessa.catalog import Catalog
from alessa.database import APPLICATION_ID, MIGRATIONS, connect
from alessa.domain.catalog import CustomerDetails, ProductDetails
from alessa.domain.finance.statistics import Period
from alessa.domain.purchases import PurchaseDates, PurchaseLine
from alessa.domain.sales import SaleDraft, SaleLine
from alessa.purchases import Purchases
from alessa.sales import CollectionDate, Sales
from alessa.statistics import Statistics

SOLD = date(2026, 11, 10)
CANCELLED = date(2026, 12, 8)
REFUNDED = date(2027, 1, 1)
NOW = datetime(2026, 12, 9, 2, tzinfo=UTC)
STAMP = NOW.isoformat()


def setup_shop(path: Path) -> tuple[Catalog, Purchases, Sales, str, str]:
    catalog = Catalog(path, lambda: NOW)
    purchases = Purchases(path, lambda: NOW)
    sales = Sales(path, lambda: NOW)
    product = catalog.add_product(ProductDetails("Producto ficticio", 15_000, 18_000))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    return catalog, purchases, sales, product, customer


def amounts(path: Path, day: date) -> dict[str, int]:
    return {i.label: i.total_minor for i in Statistics(path).report(Period(day, day)).indicators()}


def test_cash_uses_business_today_for_backdated_sale_and_accepts_distant_date(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    _, _, sales, product, customer = setup_shop(path)
    line = SaleLine(product, 1, 15_000)
    first = sales.add_sale("today", SaleDraft(customer, SOLD, "cash", (line,), 0, SOLD))
    last = sales.add_sale("distant", SaleDraft(customer, SOLD, "cash", (line,), 0, SOLD, date.max))
    assert sales.detail(first).next_collection == CollectionDate(CANCELLED)
    assert sales.detail(last).next_collection == CollectionDate(date.max)
    assert sales.detail(first).balance.total_minor == 15_000


def test_later_receipts_never_provide_cost_and_existing_purchases_can_be_linked_in_parts(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog, purchases, sales, product, customer = setup_shop(path)
    purchases.add_purchase("later-lot", PurchaseDates(CANCELLED, CANCELLED), [PurchaseLine(product, 1, 9_000)])
    assert sales.available_on({product}, SOLD) == {product: 0}
    sale = sales.add_sale("sale", SaleDraft(customer, SOLD, "cash", (SaleLine(product, 2, 15_000),), 1_000, SOLD))
    assert catalog.products()[0].stock == -1
    (pending_cost,) = sales.detail(sale).costs
    assert pending_cost.quantity == 2 and pending_cost.unit_cost_minor is None
    assert amounts(path, SOLD)["Costo de productos vendidos"] == 0
    assert purchases.cost_candidates(pending_cost.id) == ()

    first = purchases.add_purchase("one", PurchaseDates(SOLD, CANCELLED), [PurchaseLine(product, 1, 7_000)])
    (candidate,) = purchases.cost_candidates(pending_cost.id)
    assert candidate.quantity_to_link == 1
    purchases.link_cost("link-first", pending_cost.id, candidate.lot_id)
    assert amounts(path, SOLD)["Costo de productos vendidos"] == 7_000
    assert sales.sales(sale)[0].shortages == (("Producto ficticio", 1),)
    assert not next(p for p in purchases.purchases() if p.dates is None).can_confirm
    with pytest.raises(ValueError, match="vendidas"):
        purchases.cancel_purchase("cannot", first, REFUNDED, "Prueba")

    purchases.add_purchase("two", PurchaseDates(SOLD, CANCELLED), [PurchaseLine(product, 1, 8_000)])
    (candidate,) = purchases.cost_candidates(pending_cost.id)
    purchases.link_cost("link-second", pending_cost.id, candidate.lot_id)
    costs = sales.detail(sale).costs
    assert [cost.unit_cost_minor for cost in costs] == [7_000, 8_000]
    assert all(cost.revised_at == NOW for cost in costs)
    assert sales.detail(sale).balance.outstanding_minor == 29_000
    assert amounts(path, SOLD)["Ganancia bruta"] == 15_000
    assert catalog.products()[0].stock == 1
    current = sales.add_sale(
        "new", SaleDraft(customer, CANCELLED, "cash", (SaleLine(product, 1, 15_000),), 0, CANCELLED)
    )
    assert sales.detail(current).costs[0].unit_cost_minor == 9_000


def test_confirmed_late_buy_reconciles_stock_without_costing_earlier_sale(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog, purchases, sales, product, customer = setup_shop(path)
    sale = sales.add_sale("sale", SaleDraft(customer, SOLD, "cash", (SaleLine(product, 1, 15_000),), 0, SOLD))
    (pending,) = purchases.purchases()
    assert pending.can_confirm
    assert amounts(path, CANCELLED)["Compras pagadas netas"] == 0
    purchases.confirm_purchase(
        "confirm", pending.id, PurchaseDates(CANCELLED, CANCELLED), {pending.lines[0].id: 12_000}
    )
    assert catalog.products()[0].stock == 0
    assert sales.detail(sale).costs[0].unit_cost_minor is None
    assert amounts(path, SOLD)["Costo de productos vendidos"] == 0
    assert amounts(path, CANCELLED)["Compras pagadas netas"] == 12_000
    with pytest.raises(ValueError, match="faltantes"):
        purchases.cancel_purchase("cancel-used", pending.id, CANCELLED, "Recibida para cubrir faltante")


def test_sale_cancellation_releases_reservations_and_reports_refund_on_its_own_date(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog, purchases, sales, product, customer = setup_shop(path)
    purchases.add_purchase("on-time", PurchaseDates(SOLD, SOLD), [PurchaseLine(product, 1, 30_000)])
    sale = sales.add_sale("sale", SaleDraft(customer, SOLD, "cash", (SaleLine(product, 2, 25_000),), 20_000, SOLD))
    before = sales.detail(sale)
    purchases.add_purchase("later", PurchaseDates(CANCELLED, CANCELLED), [PurchaseLine(product, 1, 40_000)])
    assert catalog.products()[0].available == 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(sales.cancel_sale, "cancel", sale, CANCELLED, "Cancelación ficticia")
        second = pool.submit(sales.cancel_sale, "cancel", sale, CANCELLED, "Cancelación ficticia")
        assert first.result() == second.result() == sale

    detail = Sales(path).detail(sale)
    assert detail.cancellation is not None and detail.cancellation.refund_due_minor == 20_000
    assert detail.cancellation.refunded_on is None
    assert detail.payments == before.payments
    assert detail.outstanding_minor == 0 and detail.next_collection is None
    assert all(item.superseded_at is not None for item in detail.schedule)
    assert sales.receivables() == []
    assert catalog.products()[0].stock == 2
    assert sales.available_on({product}, CANCELLED) == {product: 2}
    assert [(m.kind, m.quantity) for m in catalog.movements(product)].count(("sale_cancellation", 2)) == 1
    with pytest.raises(ValueError, match="cancelada"):
        sales.add_payment("blocked", sale, 1, CANCELLED)
    with pytest.raises(ValueError, match="cancelada"):
        sales.adjust_total("blocked-price", sale, 52_000, "No procede")
    with pytest.raises(ValueError, match="último pago"):
        sales.refund_sale("refund", sale, date(2026, 11, 9))

    assert amounts(path, SOLD)["Ventas del periodo"] == 50_000
    assert amounts(path, SOLD)["Cobrado"] == 20_000
    assert amounts(path, CANCELLED)["Costo de productos vendidos"] == -30_000
    assert amounts(path, CANCELLED)["Ventas del periodo"] == -50_000
    assert amounts(path, REFUNDED)["Reembolsos"] == 0
    assert sales.refund_sale("refund", sale, REFUNDED) == sale
    assert sales.refund_sale("refund", sale, REFUNDED) == sale
    with pytest.raises(ValueError, match="pendiente"):
        sales.refund_sale("duplicate", sale, REFUNDED)
    assert amounts(path, REFUNDED)["Flujo neto de efectivo"] == -20_000
    assert amounts(path, REFUNDED)["Por cobrar"] == 0


def test_sale_cancellation_rolls_back_all_effects_if_inventory_reversal_fails(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog, _, sales, product, customer = setup_shop(path)
    sale = sales.add_sale("sale", SaleDraft(customer, SOLD, "cash", (SaleLine(product, 1, 15_000),), 3_000, SOLD))
    with closing(connect(path)) as connection, connection:
        connection.execute("""
            CREATE TRIGGER fail_reverse BEFORE INSERT ON inventory_movement_reversal
            BEGIN SELECT RAISE(ABORT, 'rollback'); END
        """)
    with pytest.raises(sqlite3.IntegrityError, match="rollback"):
        sales.cancel_sale("cancel", sale, CANCELLED, "Cancelación", REFUNDED)
    assert sales.detail(sale).cancellation is None and sales.detail(sale).next_collection is not None
    assert amounts(path, REFUNDED)["Reembolsos"] == 0
    assert catalog.products()[0].stock == -1
    with closing(connect(path)) as connection, connection:
        connection.execute("DROP TRIGGER fail_reverse")
    sales.cancel_sale("cancel", sale, CANCELLED, "Cancelación", REFUNDED)
    assert catalog.products()[0].stock == 0
    assert amounts(path, REFUNDED)["Reembolsos"] == 3_000


def test_independent_purchase_cancel_restore_and_shipping_restriction(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog, purchases, sales, product, customer = setup_shop(path)
    purchase = purchases.add_purchase("buy", PurchaseDates(SOLD, SOLD), [PurchaseLine(product, 2, 8_000)])
    assert purchases.cancel_purchase("cancel", purchase, CANCELLED, "Compra anulada") == purchase
    assert purchases.cancel_purchase("cancel", purchase, CANCELLED, "Compra anulada") == purchase
    assert catalog.products()[0].stock == 0
    assert sales.available_on({product}, CANCELLED) == {product: 0}
    with pytest.raises(ValueError, match="estado"):
        purchases.cancel_purchase("duplicate", purchase, CANCELLED, "Compra anulada")
    assert purchases.restore_purchase("restore", purchase, REFUNDED, "Compra rehabilitada") == purchase
    (entry,) = Purchases(path).purchases()
    assert not entry.cancelled and entry.dates is not None
    assert [(e.kind, e.on) for e in entry.events] == [("cancel", CANCELLED), ("restore", REFUNDED)]
    assert [m.kind for m in catalog.movements(product)] == ["restore", "cancel", "purchase"]
    assert catalog.products()[0].stock == 2
    assert [amounts(path, day)["Compras pagadas netas"] for day in (SOLD, CANCELLED, REFUNDED)] == [
        16_000,
        -16_000,
        16_000,
    ]
    assert [amounts(path, day)["Flujo neto de efectivo"] for day in (SOLD, CANCELLED, REFUNDED)] == [
        -16_000,
        16_000,
        -16_000,
    ]
    assert amounts(path, SOLD)["Ganancia operativa"] == 0
    after = sales.add_sale("sale", SaleDraft(customer, REFUNDED, "cash", (SaleLine(product, 1, 15_000),), 0, REFUNDED))
    assert sales.detail(after).costs[0].unit_cost_minor == 8_000
    with pytest.raises(ValueError, match="vendidas"):
        purchases.cancel_purchase("used", purchase, REFUNDED, "Compra usada")
    shipping = purchases.add_purchase("ship", PurchaseDates(REFUNDED, REFUNDED), [PurchaseLine(product, 1, 1)], 20)
    with pytest.raises(ValueError, match="envío"):
        purchases.cancel_purchase("sent", shipping, REFUNDED, "Compra con envío")
    assert amounts(path, REFUNDED)["Gastos operativos"] == 20


def test_provisional_status_events_do_not_become_cash_movements_after_confirmation(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog, purchases, sales, product, customer = setup_shop(path)
    sold = sales.add_sale("sale", SaleDraft(customer, SOLD, "cash", (SaleLine(product, 1, 15_000),), 0, SOLD))
    (pending,) = purchases.purchases()
    with pytest.raises(ValueError, match="fecha debe ser igual o posterior"):
        purchases.cancel_purchase("cancel-pending", pending.id, SOLD, "Fecha anterior al registro")
    assert purchases.purchases()[0].events == ()
    purchases.cancel_purchase("cancel-pending", pending.id, CANCELLED, "En pausa")
    assert catalog.products()[0].stock == -1
    with pytest.raises(ValueError, match="por confirmar"):
        purchases.confirm_purchase("confirm", pending.id, PurchaseDates(SOLD, SOLD), {pending.lines[0].id: 7_000})
    purchases.restore_purchase("restore-pending", pending.id, REFUNDED, "Se identificó la compra")
    purchases.confirm_purchase("confirm", pending.id, PurchaseDates(SOLD, REFUNDED), {pending.lines[0].id: 7_000})
    assert amounts(path, CANCELLED)["Compras pagadas netas"] == 0
    assert amounts(path, REFUNDED)["Compras pagadas netas"] == 7_000
    assert sales.detail(sold).costs[0].unit_cost_minor == 7_000


def legacy_fixture(path: Path) -> None:
    sold, late = SOLD.isoformat(), CANCELLED.isoformat()
    with closing(connect(path)) as connection, connection:
        for migration in MIGRATIONS[:4]:
            for statement in migration:
                connection.execute(statement)
        connection.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        connection.execute("PRAGMA user_version = 4")
        connection.execute("INSERT INTO customer VALUES ('c', 'Ficticia v4', NULL, NULL, ?, ?)", (STAMP, STAMP))
        for product_id in ("real", "late"):
            connection.execute(
                "INSERT INTO product VALUES (?, ?, ?, 100, 200, 1, ?, ?)",
                (product_id, product_id, product_id, STAMP, STAMP),
            )
        connection.execute("INSERT INTO sale VALUES ('s', 'c', ?, 'cash', 30000, 33000, ?, ?)", (sold, STAMP, STAMP))
        connection.execute(
            "INSERT INTO sale_adjustment VALUES ('a','s',30000,33000,'Motivo v4',?,'cash','cash')", (STAMP,)
        )
        connection.execute("INSERT INTO payment VALUES ('p','s','initial',10000,?,?)", (sold, STAMP))
        connection.execute("INSERT INTO payment_correction VALUES ('c1','p',1,7000,?,?)", (late, STAMP))
        connection.execute("INSERT INTO receivable_schedule VALUES ('rs','s',?,NULL,?,NULL)", (late, STAMP))
        connection.execute("INSERT INTO sale_line VALUES ('l1','s','real',0,1,15000)")
        connection.execute("INSERT INTO sale_line VALUES ('l2','s','late',1,1,15000)")
        connection.execute(
            "INSERT INTO purchase VALUES ('pc',NULL,?,?,?,'paid',?,?,'s')", (sold, sold, late, STAMP, STAMP)
        )
        connection.execute("INSERT INTO purchase_line VALUES ('pl','pc','real',1,12000,'l1')")
        connection.execute("INSERT INTO inventory_lot VALUES ('lot','real',?,?,1,1,12000,'pl')", (sold, STAMP))
        connection.execute("INSERT INTO inventory_lot VALUES ('future','late',?,?,1,0,9000,NULL)", (late, STAMP))
        connection.execute("INSERT INTO sale_cost_allocation VALUES ('est','l1',1,15000,NULL,'pl')")
        connection.execute("INSERT INTO sale_cost_allocation VALUES ('bad','l2',1,9000,'future',NULL)")
        connection.execute(
            "INSERT INTO inventory_movement VALUES ('buy','real','lot','purchase',1,?,?,NULL)", (sold, STAMP)
        )
        connection.execute(
            "INSERT INTO inventory_movement VALUES ('open','late','future','opening',1,?,?,NULL)", (late, STAMP)
        )
        connection.execute("INSERT INTO inventory_movement VALUES ('m1','real',NULL,'sale',-1,?,?,'l1')", (sold, STAMP))
        connection.execute("INSERT INTO inventory_movement VALUES ('m2','late',NULL,'sale',-1,?,?,'l2')", (sold, STAMP))


def test_restore_v4_keeps_prices_payments_estimates_and_recovered_real_cost(tmp_path: Path) -> None:
    legacy = tmp_path / "v4.sqlite3"
    legacy_fixture(legacy)
    source = legacy.read_bytes()
    live = tmp_path / "active.sqlite3"
    Catalog(live)
    backups = Backups(live)
    backups.restore(backups.prepare_restore(source))
    assert legacy.read_bytes() == source
    sales = Sales(live)
    detail = sales.detail("s")
    assert detail.original_total_minor == 30_000
    assert detail.balance.total_minor == 33_000 and detail.outstanding_minor == 26_000
    assert detail.adjustments[0].delta_minor == 3_000
    assert detail.payments[0].original.amount_minor == 10_000
    assert detail.payments[0].effective.amount_minor == 7_000
    assert detail.next_collection == CollectionDate(CANCELLED)
    real, late = detail.costs
    assert (real.prior_unit_cost_minor, real.unit_cost_minor, real.revised_at) == (15_000, 12_000, NOW)
    assert (late.prior_unit_cost_minor, late.unit_cost_minor, late.original_lot_on) == (9_000, None, CANCELLED)
    report = Statistics(live).report(Period(SOLD, SOLD))
    assert any("150.00" in line.note and "Costo real vinculado" in line.note for line in report.costs)
    assert amounts(live, SOLD)["Costo de productos vendidos"] == 12_000
    assert amounts(live, CANCELLED)["Cobrado"] == 7_000
    sales.cancel_sale("cancel", "s", CANCELLED, "Reversa migrada", REFUNDED)
    clone = tmp_path / "clone" / "clone.sqlite3"
    Catalog(clone)
    cloned = Backups(clone)
    cloned.restore(cloned.prepare_restore(backups.export()))
    assert Sales(clone).detail("s") == Sales(live).detail("s")
    assert amounts(clone, REFUNDED)["Reembolsos"] == 7_000
    with closing(connect(clone)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_failed_migration_keeps_v4_schema_and_records(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    legacy = tmp_path / "v4.sqlite3"
    legacy_fixture(legacy)
    broken = (*MIGRATIONS[:-1], (*MIGRATIONS[-1], "INSERT INTO missing_table DEFAULT VALUES"))
    monkeypatch.setattr(database, "MIGRATIONS", broken)
    with pytest.raises(sqlite3.OperationalError, match="missing_table"):
        Sales(legacy)
    with closing(connect(legacy)) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 4
        assert (
            connection.execute("SELECT unit_cost_minor FROM sale_cost_allocation WHERE id = 'est'").fetchone()[0]
            == 15_000
        )
        assert connection.execute("SELECT 1 FROM sqlite_schema WHERE name = 'sale_cancellation'").fetchone() is None
    monkeypatch.setattr(database, "MIGRATIONS", MIGRATIONS)
    assert Sales(legacy).detail("s").costs[0].unit_cost_minor == 12_000


def test_purchase_cancellation_failure_rolls_back_event_and_stock(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog, purchases, _, product, _ = setup_shop(path)
    purchase = purchases.add_purchase("buy", PurchaseDates(SOLD, SOLD), [PurchaseLine(product, 2, 8_000)])
    with closing(connect(path)) as connection, connection:
        connection.execute("""
            CREATE TRIGGER fail_reverse BEFORE INSERT ON inventory_movement_reversal
            BEGIN SELECT RAISE(ABORT, 'rollback'); END
        """)
    with pytest.raises(sqlite3.IntegrityError, match="rollback"):
        purchases.cancel_purchase("cancel", purchase, CANCELLED, "Anulada")
    assert purchases.purchases()[0].events == ()
    assert catalog.products()[0].stock == 2
    assert amounts(path, CANCELLED)["Flujo neto de efectivo"] == 0
    with closing(connect(path)) as connection, connection:
        connection.execute("DROP TRIGGER fail_reverse")
    purchases.cancel_purchase("cancel", purchase, CANCELLED, "Anulada")
    assert catalog.products()[0].stock == 0
    assert amounts(path, CANCELLED)["Flujo neto de efectivo"] == 16_000
