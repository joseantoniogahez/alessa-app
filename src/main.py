import os
import sqlite3
from pathlib import Path

import flet as ft

from alessa.catalog import Catalog
from alessa.catalog_view import CatalogView


async def main(page: ft.Page) -> None:
    """Start Alessa with its local catalog."""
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
        catalog = Catalog(Path(storage) / "Alessa" / "alessa.sqlite3")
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

    def show_home() -> None:
        view.show("Próximos cobros", ft.Text("Los cobros pendientes aparecerán aquí."))

    async def navigate(_event: ft.Event[ft.NavigationBar]) -> None:
        screens[navigation.selected_index]()

    screens = (show_home, view.show_products, view.show_customers)
    navigation = ft.NavigationBar(
        selected_index=0,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, label="Inicio"),
            ft.NavigationBarDestination(icon=ft.Icons.INVENTORY_2_OUTLINED, label="Productos"),
            ft.NavigationBarDestination(icon=ft.Icons.PEOPLE_OUTLINE, label="Clientes"),
        ],
        on_change=navigate,
    )
    page.navigation_bar = navigation
    show_home()


if __name__ == "__main__":
    ft.run(main)
