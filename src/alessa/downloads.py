from asyncio import to_thread
from pathlib import Path

import flet as ft


async def save_download(picker: ft.FilePicker, filename: str, contents: bytes) -> str | None:
    platform = picker.page.platform
    if picker.page.web or (platform is not None and platform.is_mobile()):
        return await picker.save_file(
            dialog_title="Guardar archivo",
            file_name=filename,
            src_bytes=contents,
        )
    folder = await picker.get_directory_path(dialog_title=f"Elige dónde guardar {filename}")
    if folder is None:
        return None
    return str(await to_thread(write_download, Path(folder), filename, contents))


def write_download(directory: Path, filename: str, contents: bytes) -> Path:
    original = Path(filename)
    target = directory / filename
    number = 1
    while True:
        try:
            stream = target.open("xb")
        except FileExistsError:
            number += 1
            target = directory / f"{original.stem}-{number}{original.suffix}"
            continue
        try:
            with stream:
                stream.write(contents)
        except OSError:
            target.unlink(missing_ok=True)
            raise
        return target
