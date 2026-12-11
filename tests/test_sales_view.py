import asyncio
from collections.abc import Callable, Coroutine
from datetime import UTC, date, datetime
from pathlib import Path
from typing import cast
from unittest.mock import Mock

import flet as ft

from alessa.catalog import Catalog
from alessa.catalog_view import CatalogView
from alessa.domain.catalog import CustomerDetails, Product, ProductDetails
from alessa.domain.sales import SaleDraft, SaleLine
from alessa.purchases import Purchases
from alessa.sales import Sales
from alessa.sales_view import CollectionFields, SaleLineFields, SalesView


def test_manually_edited_price_survives_when_it_matches_another_mode_default() -> None:
    product = Product("perfume", ProductDetails("Perfume", 15_000, 18_000), 1)
    line = SaleLineFields({product.id: product})
    line.product.value = product.id
    line.suggest_price("cash", product_changed=True)
    assert line.read().unit_price_minor == 15_000

    line.suggest_price("installments")
    assert line.read().unit_price_minor == 18_000
    line.suggest_price("cash")
    assert line.read().unit_price_minor == 15_000

    line.price.value = "180.00"
    line.suggest_price("installments")
    line.suggest_price("cash")
    assert line.read().unit_price_minor == 18_000


def test_cash_collection_field_opens_with_today_and_accepts_far_future() -> None:
    today = date(2026, 12, 8)
    fields = CollectionFields(today)
    assert fields.due_on.value == today.isoformat()
    fields.set_mode("installments")
    assert fields.due_on.value == ""
    fields.set_mode("cash")
    assert fields.due_on.value == today.isoformat()
    fields.due_on.value = date.max.isoformat()
    assert fields.read()[2] == date.max


def click(control: ft.TextButton | ft.FilledButton) -> None:
    click_handler = control.on_click
    assert click_handler is not None
    handler = cast(Callable[[ft.Event], Coroutine[None, None, None]], click_handler)
    asyncio.run(handler(ft.Event("click", control)))


def test_cancellation_and_refund_from_sale_detail_events(tmp_path: Path) -> None:
    def clock() -> datetime:
        return datetime(2026, 12, 9, 2, tzinfo=UTC)

    path = tmp_path / "view.sqlite3"
    catalog = Catalog(path, clock)
    sales = Sales(path, clock)
    purchases = Purchases(path, clock)
    product = catalog.add_product(ProductDetails("Ficticio", 500, 500))
    customer = catalog.add_customer(CustomerDetails("Ficticia", None))
    sold = date(2026, 12, 8)
    sale_id = sales.add_sale("sale", SaleDraft(customer, sold, "cash", (SaleLine(product, 1, 500),), 200, sold))
    body = ft.Column()
    screen = SalesView(CatalogView(Mock(spec=ft.Page), body, catalog), sales, purchases, Mock())
    screen.detail.show(sale_id)

    actions = next(item for item in body.controls if isinstance(item, ft.Row))
    cancellation = next(
        item for item in actions.controls if isinstance(item, ft.TextButton) and item.content == "Cancelar venta"
    )
    click(cancellation)
    reason = next(
        item for item in body.controls if isinstance(item, ft.TextField) and item.label == "Motivo de cancelación"
    )
    reason.value = "Dato ficticio"
    buttons = next(item for item in body.controls if isinstance(item, ft.Row))
    save = buttons.controls[0]
    assert isinstance(save, ft.FilledButton)
    click(save)
    assert sales.receivables() == []

    actions = next(item for item in body.controls if isinstance(item, ft.Row))
    refund = actions.controls[0]
    assert isinstance(refund, ft.FilledButton) and refund.content == "Registrar reembolso"
    click(refund)
    refund_date = next(item for item in body.controls if isinstance(item, ft.TextField))
    refund_date.value = "2026-12-09"
    buttons = next(item for item in body.controls if isinstance(item, ft.Row))
    save = buttons.controls[0]
    assert isinstance(save, ft.FilledButton)
    click(save)
    result = sales.detail(sale_id)
    assert result.cancellation is not None and result.cancellation.refund_minor == 200
    assert result.payments[0].original.amount_minor == 200
