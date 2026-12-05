import os
import sqlite3
from pathlib import Path

import flet as ft

from alessa.backup_view import BackupView
from alessa.backups import Backups
from alessa.catalog import Catalog
from alessa.catalog_view import CatalogView
from alessa.purchases import Purchases
from alessa.purchases_view import PurchasesView
from alessa.sales import Sales
from alessa.sales_view import SalesView
from alessa.statistics import Statistics
from alessa.statistics_view import StatisticsView


async def main(page: ft.Page) -> None:
    """Start Alessa with its local database."""
    page.title = "Alessa"
    page.theme = ft.Theme(color_scheme_seed="#6B4162")
    page.appbar = ft.AppBar(title=ft.Text("Alessa"))

    body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)
    page.add(ft.SafeArea(ft.Container(body, padding=24, expand=True), expand=True))
    try:
        storage = os.environ.get("FLET_APP_STORAGE_DATA")
        if storage is None:
            support = await ft.StoragePaths().get_application_support_directory()
            storage = str(Path(support) / "data")
        path = Path(storage) / "Alessa" / "alessa.sqlite3"
        catalog = Catalog(path)
        purchases = Purchases(path)
        sales = Sales(path)
        statistics = Statistics(path)
        backups = Backups(path)
    except (OSError, sqlite3.Error, ValueError) as error:
        message = (
            str(error)
            if isinstance(error, ValueError)
            else "No se pudo abrir la base de datos local. Revisa el almacenamiento y vuelve a abrir Alessa."
        )
        body.controls = [ft.Text(message)]
        page.update()
        return

    view = CatalogView(page, body, catalog)
    purchases_view = PurchasesView(view, purchases)
    picker = ft.FilePicker()
    page.services.append(picker)

    def show_home() -> None:
        sales_view.show_receivables()

    statistics_view = StatisticsView(view, statistics, picker, show_home)
    backup_view = BackupView(view, backups, picker, show_home)
    sales_view = SalesView(view, sales, statistics_view.show, backup_view.show)

    async def navigate(_event: ft.Event[ft.NavigationBar]) -> None:
        screens[navigation.selected_index]()

    screens = (
        sales_view.show_receivables,
        view.show_products,
        view.show_customers,
        purchases_view.show_purchases,
        purchases_view.show_expenses,
    )
    navigation = ft.NavigationBar(
        selected_index=0,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, label="Inicio"),
            ft.NavigationBarDestination(icon=ft.Icons.INVENTORY_2_OUTLINED, label="Productos"),
            ft.NavigationBarDestination(icon=ft.Icons.PEOPLE_OUTLINE, label="Clientes"),
            ft.NavigationBarDestination(icon=ft.Icons.SHOPPING_BAG_OUTLINED, label="Compras"),
            ft.NavigationBarDestination(icon=ft.Icons.RECEIPT_LONG_OUTLINED, label="Gastos"),
        ],
        on_change=navigate,
    )
    page.navigation_bar = navigation
    sales_view.show_receivables()


if __name__ == "__main__":
    ft.run(main)
