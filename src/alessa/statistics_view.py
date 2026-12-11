import sqlite3
from asyncio import to_thread
from collections.abc import Callable, Coroutine
from pathlib import Path

import flet as ft

from alessa.catalog_view import CatalogView
from alessa.domain.finance.statistics import REPORT_AREAS, Indicator, Period, ReportLine, StatisticsReport
from alessa.downloads import save_download
from alessa.excel import export_workbook
from alessa.purchases_view import date_field, read_date
from alessa.sale_detail_view import money
from alessa.statistics import Statistics


class StatisticsView:
    def __init__(
        self, screen: CatalogView, statistics: Statistics, picker: ft.FilePicker, go_home: Callable[[], None]
    ) -> None:
        self.screen = screen
        self.statistics = statistics
        self.picker = picker
        self.go_home = go_home

    def show(self) -> None:
        try:
            report = self.statistics.report(self.statistics.suggested_period())
        except sqlite3.Error:

            async def retry(_event: ft.Event) -> None:
                self.show()

            self.screen.show(
                "Estadísticas",
                ft.TextButton("Volver a inicio", on_click=self.back),
                ft.Text("No se pudieron consultar las estadísticas."),
                ft.FilledButton("Reintentar", on_click=retry),
            )
            return
        self._summary(report)

    async def back(self, _event: ft.Event) -> None:
        self.go_home()

    def _summary(self, report: StatisticsReport) -> None:
        start = date_field("Fecha inicial", report.period.start)
        end = date_field("Fecha final", report.period.end)
        status = ft.Text()
        export = ft.TextButton("Exportar periodo a Excel", icon=ft.Icons.DOWNLOAD)

        async def apply(_event: ft.Event) -> None:
            try:
                filtered = self.statistics.report(Period(read_date(start), read_date(end)))
            except ValueError as error:
                status.value = str(error)
            except sqlite3.Error:
                status.value = "No se pudo consultar el periodo. Inténtalo de nuevo."
            else:
                self._summary(filtered)
                return
            self.screen.page.update()

        async def download(_event: ft.Event) -> None:
            if export.disabled:
                return
            export.disabled = True
            status.value = "Preparando reporte…"
            self.screen.page.update()
            try:
                data = await to_thread(export_workbook, report)
                filename = f"alessa-estadisticas-{report.period.start}-{report.period.end}.xlsx"
                saved = await save_download(self.picker, filename, data)
                status.value = f"Reporte guardado · {Path(saved).name}" if saved else ""
            except ValueError as error:
                status.value = str(error)
            except (OSError, ft.FletException, RuntimeError):
                status.value = "No se pudo exportar el reporte. Revisa la ubicación e inténtalo de nuevo."
            finally:
                export.disabled = False
                self.screen.page.update()

        export.on_click = download
        self.screen.show(
            "Estadísticas",
            ft.TextButton("Volver a inicio", on_click=self.back),
            start,
            end,
            ft.FilledButton("Consultar periodo", on_click=apply),
            ft.Text(f"Periodo del {report.period.start:%d/%m/%Y} al {report.period.end:%d/%m/%Y}"),
            export,
            ft.Semantics(live_region=True, content=status),
            *self._indicator_tiles(report),
        )

    def _indicator_tiles(self, report: StatisticsReport) -> list[ft.Control]:
        indicators = report.indicators()
        tiles: list[ft.Control] = []
        for area in REPORT_AREAS:
            tiles.append(ft.Text(area, weight=ft.FontWeight.BOLD))
            tiles.extend(
                ft.ListTile(
                    title=ft.Text(indicator.label),
                    subtitle=ft.Text(
                        money(indicator.total_minor) + (" · Cálculo parcial" if indicator.partial else "")
                    ),
                    trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                    on_click=self._open_indicator(report, indicator),
                )
                for indicator in indicators
                if indicator.area == area
            )
        return tiles

    def _open_indicator(
        self, report: StatisticsReport, indicator: Indicator
    ) -> Callable[[ft.Event], Coroutine[None, None, None]]:
        async def open_detail(_event: ft.Event) -> None:
            self._detail(report, indicator)

        return open_detail

    def _detail(self, report: StatisticsReport, indicator: Indicator) -> None:
        async def back(_event: ft.Event) -> None:
            self._summary(report)

        rows: list[ft.Control] = [
            ft.TextButton("Volver a estadísticas", on_click=back),
            ft.Text(indicator.formula),
            ft.Text(f"Total {money(indicator.total_minor)}", weight=ft.FontWeight.BOLD),
        ]
        for section in indicator.sections:
            if len(indicator.sections) > 1:
                rows.append(ft.Text(f"{section.label} · {money(section.total_minor)}", weight=ft.FontWeight.BOLD))
            if section.lines:
                rows.extend(self._line_tile(line, section.sign) for line in section.lines)
            else:
                rows.append(ft.Text("Sin operaciones."))
        self.screen.show(indicator.label, *rows)

    @staticmethod
    def _line_tile(line: ReportLine, sign: int) -> ft.ListTile:
        parts = [f"{line.on:%d/%m/%Y}"]
        if line.unit_amount_minor is None:
            parts.append(f"{line.quantity} · Costo pendiente")
        else:
            parts.append(money(sign * line.amount_minor))
            if line.quantity > 1:
                parts.append(f"{line.quantity} × {money(line.unit_amount_minor)}")
        if line.event_on is not None:
            parts.append(f"Registrado el {line.event_on:%d/%m/%Y}")
        if line.note:
            parts.append(line.note)
        return ft.ListTile(title=ft.Text(line.description), subtitle=ft.Text(" · ".join(parts)))
