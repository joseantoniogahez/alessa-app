import sqlite3
from collections.abc import Callable

import flet as ft

from alessa.catalog import Catalog
from alessa.domain.catalog import CustomerDetails, OpeningStock, Product, ProductDetails
from alessa.domain.finance.money import from_minor_units

MOVEMENT_LABELS = {
    "opening": "Inventario inicial",
    "purchase": "Compra",
    "sale": "Venta",
    "adjustment": "Ajuste",
    "sale_cancellation": "Cancelación de venta",
    "cancel": "Cancelación de compra",
    "restore": "Restauración de compra",
}


def amount_field(label: str, cents: int | None = None) -> ft.TextField:
    return ft.TextField(
        label=label,
        value=str(from_minor_units(cents)) if cents is not None else "",
        hint_text="0.00",
    )


class CatalogView:
    """Render the catalog in the page's scrollable content area."""

    def __init__(self, page: ft.Page, body: ft.Column, catalog: Catalog) -> None:
        self.page = page
        self.body = body
        self.catalog = catalog

    def show(self, heading: str, *controls: ft.Control) -> None:
        self.body.controls = [
            ft.Text(heading, theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            *controls,
        ]
        self.page.update()

    def show_products(self, _event: ft.Event | None = None) -> None:
        rows: list[ft.Control] = [
            ft.FilledButton("Agregar producto", icon=ft.Icons.ADD, on_click=self.new_product),
        ]
        for product in self.catalog.products():
            details = product.details
            stock = f"{product.available} disponibles"
            if product.shortage:
                stock += f" · Faltante: {product.shortage}"
            prices = (
                f"Contado ${from_minor_units(details.cash_minor)} · "
                f"Abonos ${from_minor_units(details.installments_minor)}"
            )

            def buttons(item: Product) -> ft.Row:
                async def show_movements(_event: ft.Event) -> None:
                    self.show_movements(item)

                async def edit(_event: ft.Event) -> None:
                    self.product_form(item)

                return ft.Row(
                    controls=[
                        ft.TextButton("Movimientos", on_click=show_movements),
                        ft.TextButton("Editar", on_click=edit),
                    ],
                    wrap=True,
                )

            rows.append(
                ft.Card(
                    ft.Container(
                        ft.Column(
                            [
                                ft.Text(details.name, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                                ft.Text(prices),
                                ft.Text(stock),
                                buttons(product),
                            ],
                            spacing=4,
                        ),
                        padding=16,
                    )
                )
            )
        if len(rows) == 1:
            rows.append(ft.Text("Aún no hay productos."))
        self.show("Productos", *rows)

    async def new_product(self, _event: ft.Event) -> None:
        self.product_form()

    def product_form(self, product: Product | None = None) -> None:
        details = product.details if product else None
        name = ft.TextField(label="Nombre", value=details.name if details else "")
        cash = amount_field("Precio de contado (MXN)", details.cash_minor if details else None)
        installments = amount_field("Precio en abonos (MXN)", details.installments_minor if details else None)
        units = ft.TextField(label="Unidades iniciales (opcional)", keyboard_type=ft.KeyboardType.NUMBER)
        unit_cost = amount_field("Costo unitario inicial (MXN)")

        def save() -> None:
            values = ProductDetails.from_input(name.value or "", cash.value or "", installments.value or "")
            if product is None:
                opening = OpeningStock.from_input(units.value or "", unit_cost.value or "")
                self.catalog.add_product(values, opening)
            else:
                self.catalog.edit_product(product.id, values)

        fields: list[ft.Control] = [name, cash, installments]
        if product is None:
            fields.extend([units, unit_cost])
        self.form(
            "Editar producto" if product else "Agregar producto",
            fields,
            save,
            self.show_products,
        )

    def show_movements(self, product: Product) -> None:
        entries: list[ft.Control] = [
            ft.ListTile(
                title=ft.Text(MOVEMENT_LABELS[movement.kind]),
                subtitle=ft.Text(movement.occurred_on.strftime("%d/%m/%Y")),
                trailing=ft.Text(f"{movement.quantity:+d}"),
            )
            for movement in self.catalog.movements(product.id)
        ]
        if not entries:
            entries.append(ft.Text("Aún no hay movimientos."))
        self.show(
            f"Movimientos de {product.details.name}",
            ft.TextButton("Volver a productos", on_click=self.show_products),
            *entries,
        )

    def show_customers(self, _event: ft.Event | None = None) -> None:
        rows: list[ft.Control] = [
            ft.FilledButton("Agregar cliente", icon=ft.Icons.ADD, on_click=self.new_customer),
        ]
        for customer in self.catalog.customers():
            rows.append(
                ft.ListTile(title=ft.Text(customer.name), subtitle=ft.Text(customer.phone) if customer.phone else None)
            )
        if len(rows) == 1:
            rows.append(ft.Text("Aún no hay clientes."))
        self.show("Clientes", *rows)

    async def new_customer(self, _event: ft.Event) -> None:
        name = ft.TextField(label="Nombre")
        phone = ft.TextField(label="Teléfono (opcional)", keyboard_type=ft.KeyboardType.PHONE)

        def save() -> None:
            self.catalog.add_customer(CustomerDetails.from_input(name.value or "", phone.value or ""))

        self.form("Agregar cliente", [name, phone], save, self.show_customers)

    def form(
        self,
        heading: str,
        fields: list[ft.Control],
        save: Callable[[], None],
        on_close: Callable[[], None],
    ) -> None:
        status = ft.Text(color=ft.Colors.ERROR)
        saved = False

        async def submit(_event: ft.Event) -> None:
            nonlocal saved
            if saved:
                return
            try:
                save()
            except ValueError as error:
                status.value = str(error)
                self.page.update()
                return
            except sqlite3.Error:
                status.value = "No se pudo guardar. Revisa el almacenamiento e inténtalo de nuevo."
                self.page.update()
                return
            saved = True
            on_close()

        async def cancel(_event: ft.Event) -> None:
            on_close()

        self.show(
            heading,
            *fields,
            ft.Semantics(live_region=True, content=status),
            ft.Row(
                [
                    ft.FilledButton("Guardar", on_click=submit),
                    ft.TextButton("Cancelar", on_click=cancel),
                ]
            ),
        )
