import ipaddress
import os
from pathlib import Path
import sqlite3
import sys

import flet as ft


def restrict_external_connections(event, args):
    if event != "socket.connect":
        return
    address = args[1]
    if isinstance(address, tuple):
        host = address[0]
        if host != "localhost" and not ipaddress.ip_address(host).is_loopback:
            raise PermissionError("External network disabled for the Python probe")


def main(page: ft.Page):
    directory = Path(os.environ["FLET_APP_STORAGE_DATA"])
    directory.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(directory / "probe.sqlite3") as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS launch (id INTEGER PRIMARY KEY)")
        connection.execute("INSERT INTO launch DEFAULT VALUES")
        count = connection.execute("SELECT count(*) FROM launch").fetchone()[0]
    page.add(ft.Text(f"SQLite {sqlite3.sqlite_version} | Aperturas: {count}"))


if __name__ == "__main__":
    sys.addaudithook(restrict_external_connections)
    ft.run(main)
