import asyncio
from collections.abc import Callable, Coroutine
from typing import cast
from unittest.mock import Mock

import flet as ft

from alessa.navigation import BottomNavigation, Destination, visible_count


def test_capacity_reserves_room_for_more_only_when_needed() -> None:
    assert [visible_count(width, 8) for width in (100, 151, 152, 352, 799, 800)] == [0, 0, 1, 3, 7, 8]


def test_resize_keeps_the_active_screen_and_overflow_order() -> None:
    page = Mock(spec=ft.Page)
    labels = ("Inicio", "Productos", "Ventas", "Clientes", "Compras", "Gastos", "Estadísticas", "Respaldos")
    screens = [Mock() for _ in labels]
    navigation = BottomNavigation(
        page, tuple(Destination(label, ft.Icons.HOME, show) for label, show in zip(labels, screens, strict=True))
    )
    container = navigation.control.content

    def resize(width: int) -> None:
        asyncio.run(navigation.resize(ft.LayoutSizeChangeEvent("size_change", container, width, 64)))

    resize(352)
    overflow = navigation.row.controls[-1]
    assert isinstance(overflow, ft.Semantics) and isinstance(overflow.content, ft.PopupMenuButton)
    assert [item.content for item in overflow.content.items] == list(labels[3:])
    click = overflow.content.items[-1].on_click
    assert click is not None
    handler = cast(Callable[[ft.Event], Coroutine[None, None, None]], click)
    asyncio.run(handler(ft.Event("click", overflow.content.items[-1])))

    resize(800)
    assert len(navigation.row.controls) == 8
    assert isinstance(navigation.row.controls[-1], ft.Semantics) and navigation.row.controls[-1].selected
    resize(352)
    overflow = navigation.row.controls[-1]
    assert isinstance(overflow, ft.Semantics) and overflow.selected
    assert isinstance(overflow.content, ft.PopupMenuButton) and overflow.content.items[-1].checked
    screens[-1].assert_called_once_with()
