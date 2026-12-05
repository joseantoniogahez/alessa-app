import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from alessa.database import APPLICATION_ID, MIGRATIONS, connect, initialize


@dataclass(frozen=True, slots=True)
class PreparedRestore:
    contents: bytes


class Backups:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = Lock()
        self.previous_path = path.with_name("alessa-restauracion-previa.sqlite3")

    def export(self) -> bytes:
        with self._lock, TemporaryDirectory() as directory:
            snapshot = Path(directory) / "snapshot.sqlite3"
            self._snapshot(snapshot)
            return snapshot.read_bytes()

    def prepare_restore(self, contents: bytes) -> PreparedRestore:
        with TemporaryDirectory() as directory:
            candidate = Path(directory) / "candidate.sqlite3"
            candidate.write_bytes(contents)
            try:
                version = self._validate(candidate)
                if version < len(MIGRATIONS):
                    initialize(candidate)
                    self._validate(candidate)
            except sqlite3.Error as error:
                raise ValueError("El archivo no es un respaldo SQLite válido de Alessa.") from error
            return PreparedRestore(candidate.read_bytes())

    def restore(self, prepared: PreparedRestore) -> None:
        with self._lock, TemporaryDirectory(dir=self._path.parent) as directory:
            candidate = Path(directory) / "candidate.sqlite3"
            candidate.write_bytes(prepared.contents)
            if self._validate(candidate) != len(MIGRATIONS):
                raise ValueError("El respaldo debe estar preparado antes de restaurarlo.")
            previous = Path(directory) / "previous.sqlite3"
            self._snapshot(previous)
            previous.replace(self.previous_path)
            with closing(self._read_only(candidate)) as source, closing(self._open_live("rw")) as destination:
                self._copy_database(source, destination)

    def _snapshot(self, target: Path) -> None:
        with closing(self._open_live("ro")) as source, closing(connect(target)) as destination:
            self._copy_database(source, destination)
            destination.execute("PRAGMA journal_mode = DELETE").fetchone()

    def _open_live(self, mode: str) -> sqlite3.Connection:
        return sqlite3.connect(f"{self._path.resolve().as_uri()}?mode={mode}", uri=True)

    @staticmethod
    def _read_only(path: Path) -> sqlite3.Connection:
        return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)

    @staticmethod
    def _copy_database(source: sqlite3.Connection, destination: sqlite3.Connection) -> None:
        # Abort on lock contention instead of retrying indefinitely in sqlite3.backup().
        def progress(status: int, _remaining: int, _total: int) -> None:
            if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise sqlite3.OperationalError("La base de datos está en uso.")

        source.backup(destination, progress=progress)

    @classmethod
    def _validate(cls, candidate: Path) -> int:
        with closing(cls._read_only(candidate)) as connection:
            connection.execute("PRAGMA trusted_schema = OFF")
            app_id = connection.execute("PRAGMA application_id").fetchone()[0]
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if app_id != APPLICATION_ID or version < 1:
                raise ValueError("El archivo no es un respaldo de Alessa.")
            if version > len(MIGRATIONS):
                raise ValueError("Actualiza Alessa para restaurar un respaldo de esta versión.")
            with closing(sqlite3.connect(":memory:")) as expected:
                for migration in MIGRATIONS[:version]:
                    for statement in migration:
                        expected.execute(statement)
                if cls._schema(connection) != cls._schema(expected):
                    raise ValueError("El esquema del respaldo es incompatible con Alessa.")
            if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("El respaldo no pasó la comprobación de integridad.")
            if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise ValueError("El respaldo contiene referencias a datos que faltan.")
            return version

    @staticmethod
    def _schema(connection: sqlite3.Connection) -> list[tuple[str, str, str]]:
        return [
            (kind, name, " ".join(statement.split()))
            for kind, name, statement in connection.execute(
                "SELECT type, name, sql FROM sqlite_schema WHERE sql IS NOT NULL ORDER BY type, name"
            )
            if not name.startswith("sqlite_")
        ]
