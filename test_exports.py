"""Synthetic data only. Run with python -m unittest test_exports."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

from pdf_export import write_pdf
from word_export import write_docx


SAMPLE = """---
tarih: "2026-07-01"
saat: "09:05"
private: fixture-hidden-field
---
# Yaz atölyesi planı
## Boş bölüm
-
## Kısa özet
Başlangıç eğitimi için **iki küçük grup** oluşturulacak. İlk grubun kayıtları çarşamba günü açılacak.
## Kararlar
- Atölyeye katılım ücretsiz olacak.
- Katılımcılar çalışma dosyalarını etkinlikten önce alacak.
## Sonraki adımlar
- [ ] Ece, oturma düzenini cuma gününe kadar paylaşacak.
- [x] Örnek çalışma sayfasını hazırla.
## Açık sorular
- İkinci oturum için kaç sandalye gerekiyor?
## Döküm
- **00:00 · Mikrofon** Önce küçük bir grupla başlayalım.
- **00:14 · Sistem** İki grup için de \\[örnek\\] dosyasını hazırladım.
"""
LONG = SAMPLE + "\n".join(
    f"- **{i:02d}:17 · Sistem** Deneme satırı {i:03d}. Şimdi sıra diğer çalışma grubunda."
    for i in range(150)
) + "\n" + ("İğüşöç" * 450) + " SONKONTROL"


def qt_app():
    app = QApplication.instance() or QApplication([])
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in ("segoeui.ttf", "segoeuib.ttf", "seguisym.ttf"):
        if (fonts / name).is_file():
            QFontDatabase.addApplicationFont(str(fonts / name))
    return app


class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = qt_app()

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_protection(self):
        for export, suffix in ((write_docx, ".docx"), (write_pdf, ".pdf")):
            target = self.folder / ("Deneme" + suffix)
            with self.assertRaises(ValueError):
                export(target, "# Başlık\n## Boş\n-")
            with self.assertRaises(ValueError):
                export(target.with_suffix(".exe"), SAMPLE)
            target.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                export(target, SAMPLE)
            self.assertEqual(target.read_bytes(), b"original")

    def test_docx(self):
        path = self.folder / "Atölye.docx"
        self.assertEqual(write_docx(path, LONG), path)
        with ZipFile(path) as doc:
            self.assertIsNone(doc.testzip())
            body = ET.fromstring(doc.read("word/document.xml"))
            text = "".join(body.itertext())
            for present in ("01.07.2026", "09:05", "İki grup", "[örnek]", "SONKONTROL"):
                self.assertIn(present, text)
            for absent in ("fixture-hidden-field", "Boş bölüm", "**", "- [ ]"):
                self.assertNotIn(absent, text)

    def test_pdf(self):
        path = self.folder / "Atölye.pdf"
        self.assertEqual(write_pdf(path, LONG), path)
        data = path.read_bytes()
        self.assertTrue(data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF"))
        self.assertGreater(data.count(b"/Type /Page"), 3)
        self.assertNotIn(b"fixture-hidden-field", data)
        self.assertNotIn(b"/URI", data)

    def test_generated_modes(self):
        from minutes import generate
        speech = "- **00:00 · Sistem** Merhaba.\n- **00:05 · Mikrofon** Çarşamba görüşelim mi?"
        outputs = set()
        for mode in ("brief", "full", "verbatim"):
            note = "# Buluşma\n" + generate(mode, speech)
            docx = write_docx(self.folder / (mode + ".docx"), note)
            pdf = write_pdf(self.folder / (mode + ".pdf"), note)
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF-"))
            with ZipFile(docx) as doc:
                text = "".join(ET.fromstring(doc.read("word/document.xml")).itertext())
                self.assertIn("Çarşamba görüşelim mi?", text)
                self.assertNotIn("**", text)
                outputs.add(text)
        self.assertEqual(len(outputs), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
