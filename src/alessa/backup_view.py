import sqlite3
from asyncio import to_thread
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import flet as ft

from alessa.backups import Backups, PreparedRestore
from alessa.catalog_view import CatalogView
from alessa.domain.dates import business_today
from alessa.downloads import save_download


class BackupView:
    def __init__(
        self, screen: CatalogView, backups: Backups, picker: ft.FilePicker, go_home: Callable[[], None]
    ) -> None:
        self.screen = screen
        self.backups = backups
        self.picker = picker
        self.go_home = go_home
        self.busy = False
        self.status = ft.Text()
        self.save_button = ft.FilledButton("Guardar respaldo SQLite", on_click=self.download_current)
        self.restore_button = ft.TextButton("Elegir respaldo para restaurar", on_click=self.choose_restore)
        self.previous_button = ft.TextButton("Guardar copia anterior", on_click=self.download_previous)

    def show(self) -> None:
        if not self.busy:
            self.status.value = ""
        self.previous_button.visible = self.backups.previous_path.is_file()
        self.screen.show(
            "Respaldos",
            ft.TextButton("Volver a inicio", on_click=self.back),
            self.save_button,
            self.restore_button,
            self.previous_button,
            ft.Semantics(live_region=True, content=self.status),
        )

    async def back(self, _event: ft.Event) -> None:
        self.go_home()

    def _set_busy(self, value: bool) -> None:
        self.busy = value
        self.save_button.disabled = self.restore_button.disabled = self.previous_button.disabled = value
        self.screen.page.update()

    async def download_current(self, _event: ft.Event) -> None:
        today = business_today(lambda: datetime.now(UTC))
        await self._download(f"alessa-respaldo-{today}.sqlite3", self.backups.export)

    async def download_previous(self, _event: ft.Event) -> None:
        path = self.backups.previous_path
        await self._download(path.name, path.read_bytes)

    async def _download(self, filename: str, read_contents: Callable[[], bytes]) -> None:
        if self.busy:
            return
        self.status.value = "Preparando respaldo…"
        self._set_busy(True)
        try:
            contents = await to_thread(read_contents)
            saved = await save_download(self.picker, filename, contents)
            self.status.value = f"Respaldo guardado · {Path(saved).name}" if saved else ""
        except (OSError, sqlite3.Error, ft.FletException, RuntimeError):
            self.status.value = "No se pudo guardar el respaldo. Revisa la ubicación e inténtalo de nuevo."
        finally:
            self._set_busy(False)

    async def choose_restore(self, _event: ft.Event) -> None:
        if self.busy:
            return
        self.status.value = ""
        self._set_busy(True)
        try:
            files = await self.picker.pick_files(
                dialog_title="Elegir respaldo de Alessa",
                with_data=True,
            )
            if not files:
                return
            selected = files[0]
            self.status.value = "Verificando respaldo…"
            self.screen.page.update()
            contents = selected.bytes
            if contents is None and selected.path:
                contents = await to_thread(Path(selected.path).read_bytes)
            if contents is None:
                raise ValueError("No se pudo leer el archivo seleccionado.")
            prepared = await to_thread(self.backups.prepare_restore, contents)
            self.status.value = ""
            self._confirm(selected.name, prepared)
        except ValueError as error:
            self.status.value = str(error)
        except (OSError, ft.FletException, RuntimeError):
            self.status.value = "No se pudo abrir el archivo del respaldo."
        finally:
            self._set_busy(False)

    def _confirm(self, filename: str, prepared: PreparedRestore) -> None:
        page = self.screen.page
        progress = ft.Text()
        accept_button = ft.FilledButton("Restaurar")
        cancel_button = ft.TextButton("Cancelar")
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("¿Restaurar este respaldo?"),
            content=ft.Column(
                [
                    ft.Text(filename),
                    ft.Text(
                        "Se reemplazarán los datos actuales. Alessa guardará una copia previa en este dispositivo."
                    ),
                    ft.Semantics(live_region=True, content=progress),
                ],
                tight=True,
            ),
            actions=[cancel_button, accept_button],
        )

        async def cancel(_event: ft.Event) -> None:
            if not self.busy:
                page.pop_dialog()

        async def accept(_event: ft.Event) -> None:
            if self.busy or not dialog.open:
                return
            accept_button.disabled = cancel_button.disabled = True
            progress.value = "Restaurando…"
            self._set_busy(True)
            try:
                await to_thread(self.backups.restore, prepared)
            except (OSError, sqlite3.Error, ValueError):
                progress.value = "No se pudo restaurar el respaldo. Los datos actuales se conservaron."
            else:
                self.status.value = "Respaldo restaurado."
                self.previous_button.visible = True
                page.pop_dialog()
            finally:
                accept_button.disabled = cancel_button.disabled = False
                self._set_busy(False)

        accept_button.on_click = accept
        cancel_button.on_click = cancel
        page.show_dialog(dialog)
