import flet as ft


def main(page: ft.Page) -> None:
    """Render the initial Alessa screen."""
    page.title = "Alessa"
    page.theme = ft.Theme(color_scheme_seed="#6B4162")
    page.appbar = ft.AppBar(title=ft.Text("Alessa"))
    page.add(
        ft.SafeArea(
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text("Próximos cobros", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
                        ft.Text("Los cobros pendientes aparecerán aquí."),
                    ],
                ),
                padding=24,
            ),
        ),
    )


if __name__ == "__main__":
    ft.run(main)
