"""Local, per-user meeting history. Only text and metadata, never audio."""

import json
import os
from pathlib import Path
import sqlite3
import stat


def _check_path(path: Path, *, directory: bool) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    redirected = (stat.S_ISLNK(info.st_mode) or
                  getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    expected = (stat.S_ISDIR(info.st_mode) if directory else
                stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    if redirected or not expected:
        raise ValueError("Geçmiş için bağlantısız bir yerel klasör seçin.")


def _local_database(folder: Path) -> Path:
    folder = Path(folder)
    if ".." in folder.parts or str(folder).startswith(("\\\\", "//")):
        raise ValueError("Geçmiş yerel bir klasörde tutulmalı.")
    folder = folder.absolute()
    if os.name == "nt":
        import ctypes
        if (folder.drive.startswith("\\\\") or
                ctypes.windll.kernel32.GetDriveTypeW(folder.anchor) != 3):  # DRIVE_FIXED
            raise ValueError("Geçmiş için yerel sabit disk gerekli.")
    for directory in [*reversed(folder.parents), folder]:
        _check_path(directory, directory=True)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = folder / "meetings.sqlite3"
    for suffix in ("", "-journal", "-wal", "-shm"):
        _check_path(db.with_name(db.name + suffix), directory=False)
    return db


class Shelf:
    """SQLite stores unencrypted text in the application's private local folder."""

    def __init__(self, folder: Path):
        self._db = sqlite3.connect(_local_database(folder))
        self._db.row_factory = sqlite3.Row
        try:
            self._db.execute("PRAGMA secure_delete = ON")
            self._db.execute("PRAGMA temp_store = MEMORY")
            self._db.execute("""
                CREATE TABLE IF NOT EXISTS meetings (
                    saved INTEGER PRIMARY KEY,
                    id TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    date TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
            """)
        except Exception:
            self.close()
            raise

    def put(self, record: dict) -> None:
        if not isinstance(record["id"], str) or not record["id"].strip():
            raise ValueError("Toplantı kimliği boş olamaz.")
        payload = json.dumps(record, ensure_ascii=False, allow_nan=False)
        # A replacement receives a fresh rowid even on rapid successive saves.
        with self._db:
            self._db.execute("""
                INSERT OR REPLACE INTO meetings (id, title, date, mode, payload)
                VALUES (?, ?, ?, ?, ?)
            """, (record["id"], record["title"], record["date"], record["mode"], payload))

    def rows(self) -> list[dict]:
        return [dict(row) for row in self._db.execute(
            "SELECT id, title, date, mode FROM meetings ORDER BY saved DESC"
        )]

    def get(self, id: str) -> dict:
        row = self._db.execute("SELECT payload FROM meetings WHERE id = ?", (id,)).fetchone()
        if row is None:
            raise KeyError(id)
        return json.loads(row["payload"])

    def forget(self, id: str) -> None:
        with self._db:
            self._db.execute("DELETE FROM meetings WHERE id = ?", (id,))

    def close(self) -> None:
        self._db.close()
