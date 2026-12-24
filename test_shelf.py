"""Synthetic local-only tests for shelf.py."""

import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from shelf import Shelf


def sample():
    return dict(id=uuid4().hex, title="Örnek '); DROP TABLE meetings; --",
                date="2026-01-01 14:30", mode="brief", participants="A, B",
                transcript="İki seçenek görüşüldü.\nKarar alınmadı.",
                manual="Türkçe not • ✓", variants={"brief": "Karar yok.",
                "full": "İki seçenek görüşüldü. Karar alınmadı.",
                "verbatim": "00:01 İki seçenek görüşüldü.\n00:05 Karar alınmadı."})


class ShelfTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "local"
        self.shelf = Shelf(self.folder)
        self.addCleanup(self.shelf.close)

    def test_save_edit_reopen(self):
        a, b = sample(), sample()
        self.shelf.put(a)
        self.shelf.put(b)
        self.assertEqual([row["id"] for row in self.shelf.rows()], [b["id"], a["id"]])
        a["mode"] = "full"
        a["variants"]["full"] += "\nDüzeltme."
        a["title"] = "Güncel"
        self.shelf.put(a)
        self.shelf.close()
        reopened = Shelf(self.folder)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.rows(), [
            {k: r[k] for k in ("id", "title", "date", "mode")} for r in (a, b)
        ])
        self.assertEqual(reopened.get(a["id"]), a)
        self.assertEqual(reopened.get(b["id"]), b)

    def test_invalid_save_cannot_destroy_existing_data(self):
        a = sample()
        self.shelf.put(a)
        with self.assertRaises(sqlite3.IntegrityError):
            self.shelf.put(dict(a, title=None))
        self.assertEqual(self.shelf.get(a["id"]), a)

    def test_forget_only_affects_selected_record(self):
        a, b = sample(), sample()
        exported = self.folder.parent / "synthetic.md"
        exported.write_text("örnek", encoding="utf-8")
        a["export"] = str(exported)
        self.shelf.put(a)
        self.shelf.put(b)
        self.shelf.forget("' OR 1=1 --")
        self.assertEqual(self.shelf.get(a["id"]), a)
        self.shelf.forget(a["id"])
        with self.assertRaises(KeyError):
            self.shelf.get(a["id"])
        self.assertEqual(self.shelf.get(b["id"]), b)
        self.assertEqual(exported.read_text(encoding="utf-8"), "örnek")

    def test_rejects_redirects(self):
        with self.assertRaises(ValueError):
            Shelf(self.folder / ".." / "other")
        with self.assertRaises(ValueError):
            Shelf(Path(r"\\invalid\share"))
        source = self.folder.parent / "dummy"
        source.write_bytes(b"dummy")
        os.link(source, self.folder / "meetings.sqlite3-journal")
        with self.assertRaises(ValueError):
            Shelf(self.folder)
        self.assertEqual(source.read_bytes(), b"dummy")


if __name__ == "__main__":
    unittest.main()
