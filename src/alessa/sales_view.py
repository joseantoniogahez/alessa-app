from collections import Counter
from collections.abc import Callable
from datetime import date
from uuid import uuid4

import flet as ft

from alessa.catalog_view import CatalogView, amount_field
from alessa.domain.catalog import Product, parse_amount
from alessa.domain.finance.money import from_minor_units
from alessa.domain.sales import SaleDraft, SaleLine, SaleMode, sale_total
from alessa.purchases_view import date_field, read_date
from alessa.sale_detail_view import SaleDetailView, mode_name, money
from alessa.sales import RecordedSale, Sales


def shortage_message(shortages: tuple[tuple[str, int], ...]) -> str:
    return "Faltante de esta venta · " + ", ".join(f"{name}: {quantity}" for name, quantity in shortages)


def sale_preview(editors: list["SaleLineFields"], products: dict[str, Product]) -> tuple[str, str]:
    lines = []
    for editor in editors:
        try:
            lines.append(editor.read())
        except ValueError:
            continue
    total = f"Total acordado · ${from_minor_units(sale_total(lines))}" if lines and len(lines) == len(editors) else ""
    requested: Counter[str] = Counter()
    for line in lines:
        requested[line.product_id] += line.quantity
    shortages = [
        f"{products[key].details.name}: {products[key].available} disponibles, "
        f"faltan {units - products[key].available} para esta venta"
        for key, units in requested.items()
        if units > products[key].available
    ]
    return total, f"{'. '.join(shortages)}. Se creará una compra provisional." if shortages else ""


class SaleLineFields:
    def __init__(self, products: dict[str, Product]) -> None:
        self.products = products
        self.product = ft.Dropdown(
            label="Producto",
            options=[ft.DropdownOption(key=key, text=item.details.name) for key, item in products.items()],
        )
        self.quantity = ft.TextField(label="Unidades", value="1", keyboard_type=ft.KeyboardType.NUMBER)
        self.price = amount_field("Precio unitario (MXN)")
        self.suggestion = ""

    def suggest_price(self, mode: SaleMode, *, product_changed: bool = False) -> None:
        product = self.products.get(self.product.value or "")
        if product is None:
            return
        details = product.details
        price = details.cash_minor if mode == "cash" else details.installments_minor
        suggestion = str(from_minor_units(price))
        if product_changed or not self.price.value or self.price.value == self.suggestion:
            self.price.value = suggestion
            self.suggestion = suggestion

    def read(self) -> SaleLine:
        return SaleLine.from_input(self.product.value or "", self.quantity.value or "", self.price.value or "")


class CollectionFields:
    def __init__(self, today: date) -> None:
        self.paid = amount_field("Pago inicial (MXN)", 0)
        self.received_on = date_field("Fecha del pago inicial", today)
        self.due_on = ft.TextField(label="Fecha de cobro", hint_text="AAAA-MM-DD")
        self.due_hint = ft.Text("Si dejas la fecha de cobro vacía, se usa la fecha de venta.")
        self.expected = amount_field("Importe esperado del próximo abono (MXN, opcional)")
        self.expected.visible = False
        self.controls = [self.paid, self.received_on, self.due_on, self.due_hint, self.expected]

    def set_mode(self, mode: SaleMode) -> None:
        self.expected.visible = mode == "installments"
        self.due_on.label = "Fecha del próximo abono" if self.expected.visible else "Fecha de cobro"
        self.due_hint.visible = not self.expected.visible

    def read(self) -> tuple[int, date, date | None, int | None]:
        expected = (self.expected.value or "").strip() if self.expected.visible else ""
        return (
            parse_amount(self.paid.value or "0"),
            read_date(self.received_on),
            read_date(self.due_on) if (self.due_on.value or "").strip() else None,
            parse_amount(expected) if expected else None,
        )


class SaleLinesForm:
    def __init__(self, screen: CatalogView, products: dict[str, Product]) -> None:
        self.screen = screen
        self.products = products
        self.editors: list[SaleLineFields] = []
        self.mode: SaleMode = "cash"
        self.cards = ft.Column()
        self.total = ft.Text()
        self.notice = ft.Text()
        self.controls = [
            self.cards,
            ft.TextButton("Agregar partida", icon=ft.Icons.ADD, on_click=self.add),
            self.total,
            ft.Semantics(live_region=True, content=self.notice),
        ]
        self.append_line()

    def refresh(self) -> None:
        self.total.value, self.notice.value = sale_preview(self.editors, self.products)
        self.screen.page.update()

    def set_mode(self, mode: SaleMode) -> None:
        self.mode = mode
        for editor in self.editors:
            editor.suggest_price(mode)
        self.refresh()

    async def update_values(self, _event: ft.Event) -> None:
        self.refresh()

    async def add(self, _event: ft.Event) -> None:
        self.append_line()
        self.refresh()

    def append_line(self) -> None:
        editor = SaleLineFields(self.products)
        editor.quantity.on_change = self.update_values
        editor.price.on_change = self.update_values

        async def select_product(_event: ft.Event) -> None:
            editor.suggest_price(self.mode, product_changed=True)
            self.refresh()

        async def remove(_event: ft.Event) -> None:
            if editor in self.editors:
                self.editors.remove(editor)
                self.cards.controls.remove(card)
                self.refresh()

        editor.product.on_select = select_product
        fields = ft.Column(
            [editor.product, editor.quantity, editor.price, ft.TextButton("Quitar partida", on_click=remove)]
        )
        card = ft.Card(ft.Container(fields, padding=12))
        self.cards.controls.append(card)
        self.editors.append(editor)

    def read(self) -> tuple[SaleLine, ...]:
        return tuple(editor.read() for editor in self.editors)


class SalesView:
    def __init__(
        self, screen: CatalogView, sales: Sales, show_statistics: Callable[[], None], show_backups: Callable[[], None]
    ) -> None:
        self.screen = screen
        self.sales = sales
        self.show_statistics = show_statistics
        self.show_backups = show_backups
        self.detail = SaleDetailView(screen, sales, self.show_sales)
        self.receivable_detail = SaleDetailView(screen, sales, self.show_receivables, back_label="Volver a cobros")

    def show_receivables(self) -> None:
        today = self.sales.today()
        receivables = self.sales.receivables()

        async def open_statistics(_event: ft.Event) -> None:
            self.show_statistics()

        async def open_backups(_event: ft.Event) -> None:
            self.show_backups()

        rows: list[ft.Control] = [
            ft.Row(
                [
                    ft.FilledButton("Ventas", icon=ft.Icons.POINT_OF_SALE, on_click=self.open_sales),
                    ft.TextButton("Estadísticas", icon=ft.Icons.BAR_CHART, on_click=open_statistics),
                    ft.TextButton("Respaldos", icon=ft.Icons.SAVE_OUTLINED, on_click=open_backups),
                ],
                wrap=True,
            )
        ]
        for receivable in receivables:
            target = receivable.target
            mode = mode_name(receivable.mode)
            due = f"Fecha esperada {target.due_on:%d/%m/%Y}"
            if target.due_on < today:
                due += " · Vencido"
            elif target.due_on == today:
                due += " · Vence hoy"
            subtitle = f"{mode} · Saldo {money(receivable.outstanding_minor)}\n{due}"
            if target.expected_minor is not None:
                subtitle += f"\nImporte esperado {money(target.expected_minor)}"
            rows.append(
                ft.ListTile(
                    title=ft.Text(receivable.customer),
                    subtitle=ft.Text(subtitle),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=self.receivable_detail.open_sale(receivable.sale_id),
                )
            )
        if not receivables:
            rows.append(ft.Text("No hay cobros pendientes."))
        self.screen.show("Próximos cobros", *rows)

    async def open_sales(self, _event: ft.Event) -> None:
        self.show_sales()

    def show_sales(self, recorded: RecordedSale | None = None) -> None:
        async def home(_event: ft.Event) -> None:
            self.show_receivables()

        rows: list[ft.Control] = [
            ft.Row(
                [
                    ft.FilledButton("Registrar venta", icon=ft.Icons.ADD, on_click=self.open_form),
                    ft.TextButton("Volver a inicio", on_click=home),
                ],
                wrap=True,
            ),
        ]
        if recorded is not None:
            confirmation = "Venta guardada."
            if recorded.shortages:
                confirmation += f" {shortage_message(recorded.shortages)}. Se creó una compra «Por confirmar»."
            rows.append(ft.Semantics(live_region=True, content=ft.Text(confirmation)))
        sales = self.sales.sales()
        for sale in sales:
            detail = f"{sale.sold_on:%d/%m/%Y} · ${from_minor_units(sale.total_minor)}"
            if sale.shortages:
                detail += f"\n{shortage_message(sale.shortages)}"
            rows.append(
                ft.ListTile(
                    title=ft.Text(sale.customer),
                    subtitle=ft.Text(detail),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=self.detail.open_sale(sale.id),
                )
            )
        if not sales:
            rows.append(ft.Text("Aún no hay ventas."))
        self.screen.show("Ventas", *rows)

    async def open_form(self, _event: ft.Event) -> None:
        self.sale_form()

    def sale_form(self) -> None:
        products = {product.id: product for product in self.screen.catalog.products()}
        customers = self.screen.catalog.customer_choices()
        if not products or not customers:
            self.show_prerequisites()
            return

        key = str(uuid4())
        today = self.sales.today()
        customer = ft.Dropdown(
            label="Cliente",
            options=[
                ft.DropdownOption(key=key, text=f"{item.name} · {item.phone}" if item.phone else item.name)
                for key, item in customers
            ],
        )
        mode = ft.Dropdown(
            label="Modalidad",
            value="cash",
            options=[
                ft.DropdownOption(key="cash", text="Contado"),
                ft.DropdownOption(key="installments", text="Abonos"),
            ],
        )
        sold_on = date_field("Fecha de venta", today)
        collection = CollectionFields(today)
        lines_form = SaleLinesForm(self.screen, products)

        def selected_mode() -> SaleMode:
            return "installments" if mode.value == "installments" else "cash"

        async def mode_changed(_event: ft.Event) -> None:
            selected = selected_mode()
            collection.set_mode(selected)
            lines_form.set_mode(selected)

        recorded = None

        def save() -> None:
            nonlocal recorded
            draft = SaleDraft(
                customer.value or "",
                read_date(sold_on),
                selected_mode(),
                lines_form.read(),
                *collection.read(),
            )
            sale_id = self.sales.add_sale(key, draft)
            (recorded,) = self.sales.sales(sale_id)

        mode.on_select = mode_changed
        self.screen.form(
            "Registrar venta",
            [
                customer,
                mode,
                sold_on,
                *lines_form.controls,
                *collection.controls,
            ],
            save,
            lambda: self.show_sales(recorded),
        )

    def show_prerequisites(self) -> None:
        async def back(_event: ft.Event) -> None:
            self.show_sales()

        self.screen.show(
            "Registrar venta",
            ft.Text("Para registrar una venta, agrega al menos un producto y un cliente."),
            ft.TextButton("Volver a ventas", on_click=back),
        )
