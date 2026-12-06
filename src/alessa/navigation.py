from collections.abc import Callable, Coroutine
from dataclasses import dataclass

import flet as ft

DESTINATION_WIDTH = 100
MORE_WIDTH = 52


@dataclass(frozen=True)
class Destination:
    label: str
    icon: ft.IconData
    show: Callable[[], None]


def visible_count(width: float, total: int) -> int:
    if width >= total * DESTINATION_WIDTH:
        return total
    return max(0, int((width - MORE_WIDTH) // DESTINATION_WIDTH))


class BottomNavigation:
    def __init__(self, page: ft.Page, destinations: tuple[Destination, ...]) -> None:
        self.page = page
        self.destinations = destinations
        self.selected = 0
        self.visible = 0
        self.row = ft.Row(spacing=0, alignment=ft.MainAxisAlignment.CENTER)
        self.control = ft.SafeArea(
            ft.Container(self.row, alignment=ft.Alignment.CENTER, on_size_change=self.resize),
            avoid_intrusions_top=False,
        )
        self.render()

    async def resize(self, event: ft.LayoutSizeChangeEvent) -> None:
        count = visible_count(event.width, len(self.destinations))
        if count != self.visible:
            self.visible = count
            self.render()
            self.page.update()

    def select(self, index: int) -> None:
        self.selected = index
        self.render()
        self.destinations[index].show()

    def open_destination(self, index: int) -> Callable[[ft.Event], Coroutine[None, None, None]]:
        async def open_screen(_event: ft.Event) -> None:
            self.select(index)

        return open_screen

    def render(self) -> None:
        controls: list[ft.Control] = []
        for index, destination in enumerate(self.destinations[: self.visible]):
            active = index == self.selected
            controls.append(
                ft.Semantics(
                    selected=active,
                    content=ft.TextButton(
                        width=DESTINATION_WIDTH,
                        height=64,
                        content=ft.Column(
                            [
                                ft.Icon(destination.icon, size=22),
                                ft.Text(destination.label, size=12, weight=ft.FontWeight.BOLD if active else None),
                            ],
                            spacing=2,
                            alignment=ft.MainAxisAlignment.CENTER,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        style=ft.ButtonStyle(bgcolor=ft.Colors.SECONDARY_CONTAINER) if active else None,
                        on_click=self.open_destination(index),
                    ),
                )
            )
        if self.visible < len(self.destinations):
            active = self.selected >= self.visible
            controls.append(
                ft.Semantics(
                    selected=active,
                    content=ft.PopupMenuButton(
                        width=MORE_WIDTH,
                        height=64,
                        tooltip="Más opciones",
                        content=ft.Container(
                            ft.Icon(ft.Icons.MORE_HORIZ),
                            alignment=ft.Alignment.CENTER,
                            bgcolor=ft.Colors.SECONDARY_CONTAINER if active else None,
                            border_radius=24,
                        ),
                        items=[
                            ft.PopupMenuItem(
                                content=destination.label,
                                icon=destination.icon,
                                checked=index == self.selected,
                                on_click=self.open_destination(index),
                            )
                            for index, destination in enumerate(self.destinations[self.visible :], self.visible)
                        ],
                    ),
                )
            )
        self.row.controls = controls
