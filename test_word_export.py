"""Offline regression tests. Only synthetic notes in temporary folders."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from word_export import write_docx


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
EXAMPLE = """---
tarih: "2026-07-01"
saat: "09:05"
tags:
  - toplanti
private: dummy-internal-value
---
# Ürün görüşmesi
## Katılımcılar
-
## Gündem
- **Arayüz** ve erişim
## Aksiyonlar
- [ ] İkinci denemeyi aç
- [x] Taslağı düzenle
## Transkript
- **00:00 · Mikrofon** Şimdi <başla> & devam et.
- **01:02 · Sistem** VS Code ve \\[etiket\\] hazır.
"""


class WordTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "Deneme notu.docx"

    def read(self, text):
        self.assertEqual(write_docx(self.path, text), self.path)
        with ZipFile(self.path) as doc:
            self.assertIsNone(doc.testzip())
            return {name: ET.fromstring(doc.read(name)) for name in doc.namelist()}

    def test_note_and_paragraph_styles(self):
        doc = self.read(EXAMPLE.replace("\n", "\r\n"))["word/document.xml"]
        content = "".join(doc.itertext())
        for value in ["01.07.2026", "09:05", "Ürün görüşmesi", "Arayüz ve erişim",
                      "00:00", "Mikrofon", "Şimdi <başla> & devam et.", "01:02",
                      "Sistem", "VS Code ve [etiket] hazır."]:
            self.assertIn(value, content)
        for value in ["dummy-internal-value", "Katılımcılar", "**", "## ", "[x]"]:
            self.assertNotIn(value, content)
        self.assertEqual([n.get(W+"val") for n in doc.iter(W+"numId")], ["1", "2", "3"])
        styles = [n.get(W+"val") for n in doc.iter(W+"pStyle")]
        self.assertEqual(styles[:3], ["Title", "MeetingDate", "Heading1"])
        self.assertEqual(styles.count("Transcript"), 2)

    def test_package_uses_internal_relationships_only(self):
        parts = self.read("https://example.invalid\n![resim](file:///dummy)\n<tag>\x01")
        self.assertEqual(set(parts), {"[Content_Types].xml", "_rels/.rels", "word/document.xml",
                                      "word/numbering.xml", "word/styles.xml",
                                      "word/_rels/document.xml.rels"})
        for name, base in (("_rels/.rels", ""), ("word/_rels/document.xml.rels", "word/")):
            for rel in parts[name]:
                self.assertNotIn("TargetMode", rel.attrib)
                self.assertIn(base + rel.get("Target"), parts)
        doc = parts["word/document.xml"]
        self.assertFalse(list(doc.iter(W+"hyperlink")))
        self.assertFalse(list(doc.iter(W+"instrText")))
        self.assertIn("<tag>", "".join(doc.itertext()))

    def test_no_overwrite(self):
        self.path.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            write_docx(self.path, EXAMPLE)
        self.assertEqual(self.path.read_bytes(), b"existing")

    def test_empty_or_wrong_extension(self):
        for text in ["", "  \n", "# Toplantı\n## Notlar\n-\n## Aksiyonlar\n- [ ] Görev · Sorumlu · Tarih"]:
            with self.assertRaises(ValueError):
                write_docx(self.path, text)
        with self.assertRaises(ValueError):
            write_docx(self.path.with_suffix(".exe"), EXAMPLE)
        self.assertFalse(list(self.path.parent.iterdir()))

    def test_long_transcript(self):
        text = "\n".join(f"- **{i:02d}:00 · Sistem** Örnek satır {i}" for i in range(150))
        doc = self.read("## Transkript\n" + text)["word/document.xml"]
        styles = [n.get(W+"val") for n in doc.iter(W+"pStyle")]
        self.assertEqual(styles.count("Transcript"), 150)
        self.assertIn("Örnek satır 149", "".join(doc.itertext()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
