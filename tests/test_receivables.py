from datetime import UTC, date, datetime
from pathlib import Path

from alessa.catalog import Catalog
from alessa.domain.catalog import CustomerDetails, OpeningStock, ProductDetails
from alessa.domain.sales import SaleDraft, SaleLine
from alessa.sales import CollectionDate, Receivable, Sales

TODAY = date(2026, 12, 5)
YESTERDAY = date(2026, 12, 4)
TOMORROW = date(2026, 12, 6)
NEXT_WEEK = date(2026, 12, 12)


def test_receivables_order_active_dates_and_refresh_after_sale_changes(tmp_path: Path) -> None:
    path = tmp_path / "alessa.sqlite3"
    catalog = Catalog(path)
    sales = Sales(path, lambda: datetime(2026, 12, 6, 2, tzinfo=UTC))
    customer = catalog.add_customer(CustomerDetails("Cliente ficticio", None))
    product = catalog.add_product(ProductDetails("Perfume", 50_000, 60_000), OpeningStock(4, 30_000))
    line = SaleLine(product, 1, 50_000)
    assert sales.today() == TODAY
    assert sales.receivables() == []

    installments = sales.add_sale(
        "installments", SaleDraft(customer, TODAY, "installments", (line,), 0, TODAY, TOMORROW, 10_000)
    )
    cash_today = sales.add_sale("cash", SaleDraft(customer, TODAY, "cash", (line,), 0, TODAY))
    overdue = sales.add_sale("overdue", SaleDraft(customer, YESTERDAY, "cash", (line,), 20_000, YESTERDAY, YESTERDAY))
    settled = sales.add_sale("settled", SaleDraft(customer, TODAY, "cash", (line,), 50_000, TODAY))

    assert Sales(path).receivables() == [
        Receivable(overdue, "Cliente ficticio", "cash", 30_000, CollectionDate(YESTERDAY)),
        Receivable(cash_today, "Cliente ficticio", "cash", 50_000, CollectionDate(TODAY)),
        Receivable(installments, "Cliente ficticio", "installments", 50_000, CollectionDate(TOMORROW, 10_000)),
    ]

    sales.reschedule("reschedule", overdue, CollectionDate(NEXT_WEEK))
    assert [entry.sale_id for entry in sales.receivables()] == [cash_today, installments, overdue]
    sales.add_payment("pay", overdue, 30_000, TODAY)
    payment = sales.add_payment("partial", installments, 9_000, TODAY, CollectionDate(TOMORROW, 0))
    sales.correct_payment("correct", installments, payment, 8_000, TODAY)
    sales.adjust_total("reopen", settled, 60_000, "Demora", convert_to_installments=True, target=CollectionDate(TODAY))

    receivables = sales.receivables()
    assert len(receivables) == 3
    assert {entry.sale_id for entry in receivables[:2]} == {cash_today, settled}
    assert next(entry for entry in receivables if entry.sale_id == settled).outstanding_minor == 10_000
    assert receivables[-1] == Receivable(
        installments, "Cliente ficticio", "installments", 42_000, CollectionDate(TOMORROW, 0)
    )
