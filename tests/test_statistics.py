from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from alessa.catalog import Catalog
from alessa.domain.catalog import SQLITE_MAX_INTEGER, CustomerDetails, OpeningStock, ProductDetails
from alessa.domain.finance.statistics import Period, StatisticsReport
from alessa.domain.purchases import Expense, PurchaseDates, PurchaseLine
from alessa.domain.sales import SaleDraft, SaleLine
from alessa.purchases import Purchases
from alessa.sales import Sales
from alessa.statistics import Statistics

EARLIEST = date(2026, 11, 3)
BEFORE = date(2026, 11, 9)
START = date(2026, 11, 10)
END = date(2026, 11, 11)
DECEMBER = date(2026, 12, 1)
NOW = datetime(2026, 12, 5, 16, tzinfo=UTC)


def totals(report: StatisticsReport) -> dict[str, int]:
    return {item.label: item.total_minor for item in report.indicators()}


def test_period_figures_match_spec_and_recalculate_after_adjustment_and_payment_correction(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path, lambda: NOW)
    purchases = Purchases(path, lambda: NOW)
    sales = Sales(path, lambda: NOW)
    statistics = Statistics(path, lambda: NOW)
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    product = catalog.add_product(ProductDetails("Perfume", 20_000, 20_000))
    sample = catalog.add_product(ProductDetails("Muestra", 5_000, 5_000))
    assert statistics.suggested_period() == Period(NOW.date(), NOW.date())
    purchases.add_purchase("preperiod", PurchaseDates(EARLIEST, EARLIEST), [PurchaseLine(sample, 1, 0)])
    purchases.add_purchase("first", PurchaseDates(START, START), [PurchaseLine(product, 2, 8_000)], 3_000)
    purchases.add_purchase("second", PurchaseDates(END, END), [PurchaseLine(product, 2, 10_000)])
    purchases.add_expense("expense", Expense("Empaque", 2_000, END, END, False))
    sales.add_sale("old", SaleDraft(customer, BEFORE, "cash", (SaleLine(sample, 1, 5_000),), 0, BEFORE))
    lines = (SaleLine(product, 2, 16_667), SaleLine(product, 1, 16_666))
    sale = sales.add_sale("sale", SaleDraft(customer, END, "cash", lines, 20_000, END))
    period = Period(START, END)
    assert statistics.suggested_period() == Period(EARLIEST, NOW.date())
    assert totals(statistics.report(period))["Ventas del periodo"] == 50_000
    sales.adjust_total("adjust", sale, 60_000, "Cambio por demora", convert_to_installments=True)

    report = Statistics(path).report(period)
    assert totals(report) == {
        "Ventas del periodo": 60_000,
        "Cobrado": 20_000,
        "Por cobrar": 45_000,
        "Compras pagadas netas": 36_000,
        "Gastos operativos": 5_000,
        "Reembolsos": 0,
        "Costo de productos vendidos": 26_000,
        "Ganancia bruta": 34_000,
        "Ganancia operativa": 29_000,
        "Flujo neto de efectivo": -21_000,
    }
    assert [line.amount_minor for line in report.shipping] == [3_000]
    assert sorted((line.quantity, line.unit_amount_minor) for line in report.costs) == [(1, 10_000), (2, 8_000)]
    assert totals(statistics.report(Period(DECEMBER, DECEMBER)))["Cobrado"] == 0

    payment = sales.detail(sale).payments[0]
    sales.correct_payment("correct", sale, payment.id, 10_000, DECEMBER)
    november = totals(statistics.report(period))
    december = statistics.report(Period(DECEMBER, DECEMBER))
    assert november["Cobrado"] == 0
    assert november["Ventas del periodo"] == 60_000
    assert november["Ganancia operativa"] == 29_000
    assert november["Flujo neto de efectivo"] == -41_000
    assert totals(december)["Por cobrar"] == 55_000
    assert totals(december)["Ventas del periodo"] == 0
    assert [(line.reference, line.on, line.amount_minor) for line in december.collected] == [
        (payment.id, DECEMBER, 10_000)
    ]


def test_pending_cost_updates_when_real_purchase_is_eligible(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path, lambda: NOW)
    purchases = Purchases(path, lambda: NOW)
    sales = Sales(path, lambda: NOW)
    statistics = Statistics(path, lambda: NOW)
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    catalog = Catalog(path, lambda: datetime(2026, 11, 10, 16, tzinfo=UTC))
    product = catalog.add_product(ProductDetails("Perfume", 15_000, 15_000), OpeningStock(1, 9_000))
    sales.add_sale("short", SaleDraft(customer, START, "cash", (SaleLine(product, 2, 15_000),), 0, START))
    period = Period(START, END)
    report = statistics.report(period)
    assert not report.purchases
    assert totals(report)["Ganancia bruta"] == 21_000
    assert [line.unit_amount_minor for line in report.costs if line.cost_pending] == [None]
    assert "Cálculo parcial" in next(i.formula for i in report.indicators() if i.label == "Ganancia bruta")

    (pending,) = purchases.purchases()
    purchases.confirm_purchase("confirm", pending.id, PurchaseDates(START, END), {pending.lines[0].id: 12_000})
    confirmed = Statistics(path).report(period)
    assert totals(confirmed)["Compras pagadas netas"] == 12_000
    assert totals(confirmed)["Costo de productos vendidos"] == 21_000
    assert totals(confirmed)["Ganancia bruta"] == 9_000
    assert [line.event_on for line in confirmed.costs if line.event_on] == [NOW.date()]
    assert not any(line.cost_pending for line in confirmed.costs)


def test_report_uses_exact_integers_above_sqlite_integer_range(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path, lambda: NOW)
    purchases = Purchases(path, lambda: NOW)
    sales = Sales(path, lambda: NOW)
    statistics = Statistics(path, lambda: NOW)
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    product = catalog.add_product(ProductDetails("Perfume", 1, 1))
    purchases.add_purchase("purchase", PurchaseDates(START, END), [PurchaseLine(product, 2, SQLITE_MAX_INTEGER)])
    sales.add_sale("sale", SaleDraft(customer, END, "cash", (SaleLine(product, 2, 1),), 0, END))
    report = totals(statistics.report(Period(END, END)))
    assert report["Compras pagadas netas"] == 2 * SQLITE_MAX_INTEGER
    assert report["Costo de productos vendidos"] == 2 * SQLITE_MAX_INTEGER
    assert report["Ganancia operativa"] == 2 - 2 * SQLITE_MAX_INTEGER
    assert report["Flujo neto de efectivo"] == -2 * SQLITE_MAX_INTEGER
    assert statistics.suggested_period().start == START


def test_suggested_period_uses_earliest_sale_purchase_or_expense(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path, lambda: NOW)
    purchases = Purchases(path, lambda: NOW)
    sales = Sales(path, lambda: NOW)
    statistics = Statistics(path, lambda: NOW)
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    product = catalog.add_product(ProductDetails("Perfume", 100, 100))
    purchases.add_expense("expense", Expense("Empaque", 200, END, END, False))
    assert statistics.suggested_period().start == END
    purchases.add_purchase("purchase", PurchaseDates(START, END), [PurchaseLine(product, 1, 50)])
    assert statistics.suggested_period().start == START
    sales.add_sale("sale", SaleDraft(customer, BEFORE, "cash", (SaleLine(product, 1, 100),), 0, BEFORE))
    assert statistics.suggested_period().start == BEFORE
    with pytest.raises(ValueError, match="fecha inicial"):
        Period(END, START)
