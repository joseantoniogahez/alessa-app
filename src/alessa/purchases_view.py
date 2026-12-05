from datetime import date
from uuid import uuid4

import flet as ft

from alessa.catalog_view import CatalogView, amount_field
from alessa.domain.catalog import Product, parse_amount
from alessa.domain.finance.money import from_minor_units
from alessa.domain.purchases import Expense, PurchaseDates, PurchaseLine
from alessa.purchases import Purchases, StoredPurchase


def date_field(label: str, today: date) -> ft.TextField:
    return ft.TextField(label=label, value=today.isoformat(), hint_text="AAAA-MM-DD")


def read_date(field: ft.TextField) -> date:
    value = (field.value or "").strip()
    try:
        selected = date.fromisoformat(value)
        if selected.isoformat() == value:
            return selected
    except ValueError:
        pass
    label = field.label if isinstance(field.label, str) else "Fecha"
    raise ValueError(f"{label}: usa el formato AAAA-MM-DD.")


class PurchaseLineFields:
    def __init__(self, products: list[Product]) -> None:
        self.product = ft.Dropdown(
            label="Producto",
            options=[ft.DropdownOption(key=product.id, text=product.details.name) for product in products],
        )
        self.units = ft.TextField(label="Unidades recibidas", keyboard_type=ft.KeyboardType.NUMBER)
        self.cost = amount_field("Costo unitario (MXN)")
        self.controls = ft.Column([self.product, self.units, self.cost])

    def read(self) -> PurchaseLine:
        return PurchaseLine.from_input(self.product.value or "", self.units.value or "", self.cost.value or "")


class PurchasesView:
    def __init__(self, screen: CatalogView, purchases: Purchases) -> None:
        self.screen = screen
        self.purchases = purchases

    def show_purchases(self) -> None:
        rows: list[ft.Control] = [ft.FilledButton("Registrar compra", icon=ft.Icons.ADD, on_click=self.new_purchase)]
        purchases = self.purchases.purchases()
        rows.extend(self.purchase_card(purchase) for purchase in purchases)
        if not purchases:
            rows.append(ft.Text("Aún no hay compras."))
        self.screen.show("Compras", *rows)

    def purchase_card(self, purchase: StoredPurchase) -> ft.Card:
        async def confirm(_event: ft.Event) -> None:
            self.purchase_form(purchase)

        if purchase.dates is None:
            heading = f"Por confirmar · {purchase.created_on:%d/%m/%Y}"
        else:
            heading = f"Pagada · {purchase.dates.paid_on:%d/%m/%Y}"
        entries: list[ft.Control] = [ft.Text(heading, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)]
        if purchase.dates is not None and purchase.dates.received_on != purchase.dates.paid_on:
            entries.append(ft.Text(f"Recibida el {purchase.dates.received_on:%d/%m/%Y}"))
        entries.extend(
            ft.Text(
                f"{line.product_name} · {line.details.quantity} × ${from_minor_units(line.details.unit_cost_minor)}"
            )
            for line in purchase.lines
        )
        if purchase.dates is None:
            entries.append(ft.TextButton("Confirmar compra", on_click=confirm))
        return ft.Card(ft.Container(ft.Column(entries, spacing=4), padding=16))

    async def new_purchase(self, _event: ft.Event) -> None:
        self.purchase_form()

    def purchase_form(self, purchase: StoredPurchase | None = None) -> None:
        key = str(uuid4())
        today = self.purchases.today()
        received = date_field("Fecha de recepción", today)
        paid = date_field("Fecha de pago", today)
        shipping = amount_field("Envío de la compra (MXN, opcional)")
        fields: list[ft.Control] = [received, paid]
        line_fields: list[PurchaseLineFields] = []
        costs: dict[str, ft.TextField] = {}
        if purchase is None:
            fields.extend(self.new_lines_form(line_fields))
        else:
            costs = {
                line.id: amount_field("Costo unitario (MXN)", line.details.unit_cost_minor) for line in purchase.lines
            }
            fields.append(ft.Text("Confirma solo si esta compra se recibió y se pagó."))
            for line in purchase.lines:
                fields.extend([ft.Text(f"{line.details.quantity} × {line.product_name}"), costs[line.id]])

        def save() -> None:
            dates = PurchaseDates(read_date(received), read_date(paid))
            shipping_minor = parse_amount(shipping.value or "0")
            if purchase is None:
                self.purchases.add_purchase(key, dates, [line.read() for line in line_fields], shipping_minor)
            else:
                self.purchases.confirm_purchase(
                    key,
                    purchase.id,
                    dates,
                    {line_id: parse_amount(cost.value or "") for line_id, cost in costs.items()},
                    shipping_minor,
                )

        self.screen.form(
            "Registrar compra" if purchase is None else "Confirmar compra",
            [*fields, shipping],
            save,
            self.show_purchases,
        )

    def new_lines_form(self, editors: list[PurchaseLineFields]) -> tuple[ft.Column, ft.Control]:
        products = self.screen.catalog.products()
        cards = ft.Column()

        async def add(_event: ft.Event) -> None:
            append_card()
            self.screen.page.update()

        def append_card() -> None:
            fields = PurchaseLineFields(products)
            card = ft.Card(ft.Container(fields.controls, padding=12))

            async def remove(_event: ft.Event) -> None:
                if fields not in editors:
                    return
                editors.remove(fields)
                cards.controls.remove(card)
                self.screen.page.update()

            fields.controls.controls.append(ft.TextButton("Quitar partida", on_click=remove))
            editors.append(fields)
            cards.controls.append(card)

        if not products:
            return cards, ft.Text("Para registrar una compra, agrega primero un producto desde Productos.")
        append_card()
        return cards, ft.TextButton("Agregar partida", icon=ft.Icons.ADD, on_click=add)

    def show_expenses(self) -> None:
        rows: list[ft.Control] = [ft.FilledButton("Registrar gasto", icon=ft.Icons.ADD, on_click=self.new_expense)]
        for expense in self.purchases.expenses():
            detail = f"Pagado el {expense.paid_on:%d/%m/%Y}"
            if expense.is_shipping:
                detail += " · Envío de compra" if expense.purchase_id else " · Envío"
            rows.append(
                ft.ListTile(
                    title=ft.Text(expense.name),
                    subtitle=ft.Text(detail),
                    trailing=ft.Text(f"${from_minor_units(expense.amount_minor)}"),
                )
            )
        if len(rows) == 1:
            rows.append(ft.Text("Aún no hay gastos registrados."))
        self.screen.show("Gastos", *rows)

    async def new_expense(self, _event: ft.Event) -> None:
        key = str(uuid4())
        name = ft.TextField(label="Nombre del gasto")
        amount = amount_field("Importe (MXN)")
        paid = date_field("Fecha de pago", self.purchases.today())
        shipping = ft.Checkbox(label="Es un envío")

        def save() -> None:
            paid_on = read_date(paid)
            expense = Expense(
                name.value or "", parse_amount(amount.value or ""), paid_on, paid_on, bool(shipping.value)
            )
            self.purchases.add_expense(key, expense)

        self.screen.form("Registrar gasto", [name, amount, paid, shipping], save, self.show_expenses)
