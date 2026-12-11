import os
import sqlite3
from pathlib import Path

import flet as ft

from alessa.backup_view import BackupView
from alessa.backups import Backups
from alessa.catalog import Catalog
from alessa.catalog_view import CatalogView
from alessa.navigation import BottomNavigation, Destination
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
        print(f"{storage=}")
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
        navigation.select(0)

    statistics_view = StatisticsView(view, statistics, picker, show_home)
    backup_view = BackupView(view, backups, picker, show_home)
    sales_view = SalesView(view, sales, purchases, show_home)
    navigation = BottomNavigation(
        page,
        (
            Destination("Inicio", ft.Icons.HOME_OUTLINED, sales_view.show_receivables),
            Destination("Productos", ft.Icons.INVENTORY_2_OUTLINED, view.show_products),
            Destination("Ventas", ft.Icons.POINT_OF_SALE, sales_view.show_sales),
            Destination("Clientes", ft.Icons.PEOPLE_OUTLINE, view.show_customers),
            Destination("Compras", ft.Icons.SHOPPING_BAG_OUTLINED, purchases_view.show_purchases),
            Destination("Gastos", ft.Icons.RECEIPT_LONG_OUTLINED, purchases_view.show_expenses),
            Destination("Estadísticas", ft.Icons.BAR_CHART, statistics_view.show),
            Destination("Respaldos", ft.Icons.SAVE_OUTLINED, backup_view.show),
        ),
    )
    page.controls.append(navigation.control)
    show_home()


if __name__ == "__main__":
    ft.run(main)
