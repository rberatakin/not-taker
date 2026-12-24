"""Not Taker • Windows desktop. No microphone access at startup."""
import sys
from datetime import datetime
from functools import partial
from pathlib import Path
import meeting_links
import re
from threading import Event, Thread
from time import monotonic
from queue import Queue, Empty
import html

import notes
import recorder
import speech_v2 as speech
import micwatch

import vocabulary
import word_export
from PySide6.QtCore import Qt, QTimer, QSettings, QLockFile, QUrl
from PySide6.QtGui import (QIcon, QPixmap, QPainter, QColor, QFont, QKeySequence,
                           QDesktopServices, QShortcut, QTextCursor, QSyntaxHighlighter, QTextCharFormat)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QFrame, QPlainTextEdit, QPushButton, QLineEdit, QCheckBox, QComboBox, QProgressBar,
    QMessageBox, QFileDialog, QStackedWidget, QTextBrowser, QDialog,
    QSizePolicy, QScrollArea, QListWidget, QListWidgetItem, QSystemTrayIcon, QMenu)

ACCENT = "#A78BFA"
GREEN = "#74DFC1"
RED = "#FF898E"

# Hand-authored line icons on a 24 px grid.
SHAPES = {
 "history": "M4 11a8 8 0 1 1 1 6 M4 4v7h7 M12 8v5l3 2",
 "tray": "M4 15v4h16v-4 M12 3v11 M7 9l5 5 5-5",
 "mic": "M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0z M5 10v2a7 7 0 0 0 14 0v-2 M12 19v3",
 "audio": "M3 16v-4a9 9 0 0 1 18 0v4 M3 13h4v7H5a2 2 0 0 1-2-2z M21 13h-4v7h2a2 2 0 0 0 2-2z",
 "folder": "M3 6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
 "wave": "M3 10v4 M7 6v12 M12 3v18 M17 7v10 M21 10v4",
 "disk": "M4 3h13l4 4v14H4z M8 3v6h8V3 M8 21v-8h9v8",
 "rotate": "M20 10a8 8 0 1 0-1 6 M20 4v6h-6",
 "play": "M7 4l12 8-12 8z",
 "note": "M5 3h10l4 4v14H5z M9 12h6 M9 16h4 M14 3v5h5",
 "edit": "M4 20l5-1L21 7l-4-4L5 15z M14 6l4 4",
 "stop": "M6 6h12v12H6z",
 "check": "M4 12l5 5L20 6",
 "eye": "M2 12Q12-3 22 12Q12 27 2 12 M9 12a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
 "lock": "M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3 M12 14v3",
 "down": "M6 9l6 6 6-6",
}


def picture(shape, color=ACCENT, size=18):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path '
           f'd="{SHAPES[shape]}" fill="none" stroke="{color}" stroke-width="1.9" '
           'stroke-linejoin="round" stroke-linecap="round"/></svg>')
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    with QPainter(pix) as painter:
        QSvgRenderer(svg.encode()).render(painter)
    pix.setDevicePixelRatio(2)
    return pix


def logo():
    icon=notes.LOCAL/"monogram.png"
    if icon.is_file() and not icon.is_symlink():
        pic=QPixmap(str(icon))
        if not pic.isNull():
            return pic.scaled(80,80,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    return picture("wave", ACCENT, 40)


def box(parent, vertical=True, spacing=8, margins=(0, 0, 0, 0)):
    layout = (QVBoxLayout if vertical else QHBoxLayout)(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def line(layout, spacing=8):
    h = QHBoxLayout()
    h.setSpacing(spacing)
    layout.addLayout(h)
    return h


def label(layout, text, kind="normal", wrap=False, stretch=0):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(kind)
    w.setWordWrap(wrap)
    layout.addWidget(w, stretch)
    return w


def button(layout, text, fn, kind="flat", icon=None, stretch=0):
    w = QPushButton(text)
    w.setObjectName(kind)
    w.setCursor(Qt.PointingHandCursor)
    if icon:
        w.setIcon(QIcon(picture(icon, "#181426" if kind in ["main","stop"] else "#C4B3FA")))
    w.clicked.connect(lambda _=False: fn())
    layout.addWidget(w, stretch)
    return w


def chip(layout, key, text):
    icon = label(layout, "")
    icon.setPixmap(picture(key))
    icon.setFixedWidth(18)
    return label(layout, text, "lead")


def ask(parent, title, body):
    return QMessageBox.question(parent, title, body, QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes


def raw_sessions():
    try:
        notes.RAW.lstat()
    except FileNotFoundError:
        return []
    if not notes.RAW.is_dir() or notes.RAW.is_symlink() or notes.RAW.is_junction():
        raise OSError("Kayıt klasörüne erişilemiyor.")
    return [p for p in notes.RAW.iterdir() if re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{12}", p.name)
            and p.is_dir() and not p.is_junction() and not p.is_symlink()]


class MarkdownColors(QSyntaxHighlighter):
    """Highlight source without adding characters to the saved note."""
    def highlightBlock(self, row):
        def tint(start, count, shade, bold=False):
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(shade))
            if bold:
                fmt.setFontWeight(QFont.DemiBold)
            self.setFormat(start, count, fmt)

        if self.currentBlock().blockNumber() == 0 and row == "---":
            self.setCurrentBlockState(1)
            tint(0, len(row), "#9998AB")
        elif self.previousBlockState() == 1:
            self.setCurrentBlockState(0 if row == "---" else 1)
            tint(0, len(row), "#9998AB")
        elif row.startswith("# "):
            tint(0, len(row), "#F5F5F7", True)
        elif row.startswith("## "):
            tint(0, len(row), "#BDA6FF", True)
        elif row.startswith("- **") and (end := row.find("**", 4)) >= 4:
            tint(0, end+2, GREEN, True)
        elif row.startswith("- ["):
            tint(0, 5, ACCENT, True)


class Reminder(QWidget):
    """A brief non-modal invitation. No recording action or device selection."""
    def __init__(self, owner):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setObjectName("toast")
        self.setFixedWidth(410)
        lay = box(self, margins=(18, 14, 18, 15))
        cap = line(lay)
        chip(cap, "mic", "Toplantı notu alalım mı?")
        cap.addStretch()
        button(cap, "×", self.hide)
        label(lay, "Başka bir uygulama mikrofonu kullanıyor. Kayıt kapalı.", "muted", True)
        actions = line(lay)
        button(actions, "10 dk ertele", owner.snooze)
        actions.addStretch()
        button(actions, "Hazırlığı aç", owner.prepare_only, "main", "note")
        self.expiry = QTimer(self, singleShot=True, interval=22000)
        self.expiry.timeout.connect(self.hide)

    def show_hint(self):
        self.adjustSize()
        work = QApplication.primaryScreen().availableGeometry()
        self.move(work.right()-self.width()-18, work.bottom()-self.height()-18)
        self.show()
        self.expiry.start()


class Shell(QWidget):
    def signal(self, kind, value):
        self.events.put((kind, value))

    def watch_worker(self):
        watcher = micwatch.Watcher()
        previous = None
        try:
            while not self.shutdown.is_set():
                if watcher.poll(self.listen.is_set()):
                    self.signal("hint", None)
                if watcher.error != previous:
                    previous = watcher.error
                    self.signal("watch_status", previous)
                self.shutdown.wait(1.65)
        finally:
            watcher.close()

    def toggle_watch(self):
        if self.prefs is not None:
            self.prefs.setValue("reminder", self.watch.isChecked())
            self.prefs.sync()
        self.snooze_until = 0
        self.watch_status.clear()
        self.toast.hide()
        self.controls()

    def snooze(self):
        self.snooze_until = monotonic()+600
        self.watch_status.setText("10 dk ara")
        self.toast.hide()
        self.controls()

    def set_state(self, key, text, color=GREEN):
        self.state = key
        self.status.setText("●  " + text)
        self.status.setStyleSheet("color:"+color)
        self.setWindowTitle(f"{text}   /   Not Taker 0.5")
        self.controls()

    @staticmethod
    def device_key(d):
        # Device indices may change when Windows devices are reconnected.
        return "|".join(str(d.get(k, "")) for k in (
            "name", "hostApi", "maxInputChannels", "defaultSampleRate", "isLoopbackDevice"))

    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip("Not Taker · Kayıt kapalı")
        self.tray_menu = QMenu(self)
        self.tray_menu.addAction("Not Taker’ı aç", self.restore_window)
        self.tray_menu.addAction("Çık", self.quit_tray)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self.tray_trigger)
        self.tray_btn.show()

    def tray_trigger(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.restore_window()

    def restore_window(self):
        if self.tray:
            self.tray.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_tray(self):
        self.restore_window()
        self.close()

    def to_tray(self):
        if not self.tray or self.state != "idle" or not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.consent.setChecked(False)
        self.tray.setToolTip("Not Taker · Kayıt kapalı · " +
                             ("Mikrofon uyarısı açık" if self.watch.isChecked() else "Uyarılar kapalı"))
        self.tray.show()
        self.hide()

    def set_terms(self, terms):
        self.glossary.setText(terms)
        if self.prefs:
            self.prefs.setValue("terms", terms)
            self.prefs.sync()

    def terms(self):
        d = QDialog(self)
        d.setWindowTitle("Kişisel sözlük")
        d.setMinimumWidth(470)
        v = box(d, margins=(20,18,20,18), spacing=12)
        label(v, "Terimlerini yönet", "lead")
        label(v,"En fazla 20 terimi virgülle ayır. Yalnızca gerekli kelimeleri kullan. "
              "İpuçları bazen hatalı eklemelere neden olabilir.", "muted", True)
        edit = QPlainTextEdit(self.glossary.text())
        edit.setMaximumHeight(125)
        v.addWidget(edit)
        self.term_checks = []
        candidates = vocabulary.suggestions(self.original, self.variants.get('verbatim',''), self.glossary.text())
        if candidates:
            label(v,"Düzeltmelerinden öneriler", "over")
            for term in candidates:
                check = QCheckBox(term)
                v.addWidget(check)
                self.term_checks.append((check,term))
        label(v, "Seçilen terimler bu bilgisayarda saklanır. Sözlük doluysa en sondakiler çıkar.", "muted", True)
        actions = line(v)
        button(actions,"Varsayılan",lambda: edit.setPlainText(speech.DEFAULT_GLOSSARY))
        actions.addStretch()
        button(actions,"Vazgeç", d.reject)
        button(actions,"Kaydet", d.accept, "main")
        if d.exec():
            selected = [term for check,term in self.term_checks if check.isChecked()]
            self.set_terms(vocabulary.merge(edit.toPlainText(), selected))
            self.info.setText("Kişisel sözlük güncellendi. Yeni terimler bir sonraki kayıtta kullanılır.")
        self.term_checks.clear()
        

    def scan(self):
        if self.state != "idle":
            return
        self.consent.setChecked(False)
        self.set_state("scan","Aygıt aranıyor",ACCENT)
        self.previous_choices = [self.device_key(g[s.currentIndex()]) if s.currentIndex() >= 0 else ""
                                 for s,g in zip(self.selectors,self.groups)]
        def worker():
            try:
                self.signal("devices", recorder.discover())
            except Exception as exc:
                self.signal("devices", str(exc)[:190])
        Thread(target=worker, daemon=True).start()

    def begin(self):
        if self.stage != "capture" or self.state != "idle" or not self.consent.isChecked() or not self.isVisible() or self.isMinimized():
            return
        if any(b.currentIndex() < 0 for b in self.selectors):
            return
        if not self.model_ready():
            self.consent.setChecked(False)
            return
        devices = [group[w.currentIndex()] for group,w in zip(self.groups,self.selectors)]
        keep = self.keep.isChecked()
        prompt = ("Mikrofon ve çıkıştaki tüm sesler kayda girecek.\n" +
                  "\n".join(d["name"] for d in devices) + "\n\n" +
                  ("Ses dosyaları yerelde kalacak. Saklama iznini de doğrula."
                   if keep else "Ses saklama kapalı. İşlem sonunda geçici dosyalar silinmeye çalışılır.") +
                  "\nTüm katılımcılar izin verdi mi? Kaydı başlatalım mı?")
        self.consent.setChecked(False)
        if not ask(self, "Kayıt onayı", prompt) or self.isMinimized() or not self.isVisible():
            return
        if self.prefs:
            for i,d in enumerate(devices):
                self.prefs.setValue(f"device{i}", self.device_key(d))
            self.prefs.sync()
        quality, glossary = self.quality.currentData(), self.glossary.text()
        recognize = partial(speech.transcribe, language=self.lang.currentData(),
                            quality=quality, glossary=glossary)
        self.keep_requested=keep
        self.audio_id=""
        self.cleanup_pending=False
        self.keep.setChecked(False)
        self.last_tick = monotonic()
        self.stop = Event()
        self.clock.setText("00:00")
        self.set_state("starting","Başlatılıyor", RED)
        self.info.setText("Küçültmek kaydı durdurur. En fazla 60 dakika. " +
                          ("Ses bu bilgisayarda saklanacak." if keep else "Ses saklanmayacak."))
        self.repaint()
        Thread(target=recorder.run, args=(devices,keep,True,self.stop,self.signal,lambda:self.last_tick),
               kwargs={"recognize":recognize, "preflight":partial(speech.verify_model,quality)},
               daemon=False).start()

    def end(self):
        if self.state in ("starting","live"):
            self.stop.set()
            self.set_state("stopping","Durduruluyor", RED)

    def check_visibility(self):
        if self.state in ("starting","live") and (self.isMinimized() or not self.isVisible()):
            self.end()

    def changeEvent(self, event):
        super().changeEvent(event)
        if hasattr(self, "halt"):
            self.check_visibility()

    def closeEvent(self, event):
        if self.state != "idle":
            event.ignore()
            self.end()
            self.info.setText("Akışların kapanmasını ve işlemin bitmesini bekle. Ardından kapat.")
            return
        if self.dirty and not ask(self,"Kapat","Kaydedilmemiş notu bırakmak istiyor musun?"):
            event.ignore()
            return
        self.shutdown.set()
        self.timer.stop()
        self.shelf.close()
        if self.tray:
            self.tray.hide()
        self.toast.close()
        event.accept()

    def tick(self):
        self.last_tick = monotonic()
        self.check_visibility()
        if self.snooze_until and monotonic() >= self.snooze_until:
            self.snooze_until = 0
            self.watch_status.clear()
            self.controls()
        while True:
            try:
                kind, val = self.events.get_nowait()
            except Empty:
                break
            if kind == "hint" and self.listen.is_set() and self.state == "scan":
                self.after_scan_hint = True
            elif kind == "hint" and self.listen.is_set() and self.state == "idle":
                if not QApplication.activeModalWidget():
                    self.toast.show_hint()
            elif kind == "watch_status":
                self.watch_status.setText("Erişilemiyor" if val else "")
                self.watch_status.setToolTip(val or "")
            elif kind == "devices":
                self.groups = ([],[]) if isinstance(val,str) else val
                for i,(sel,group) in enumerate(zip(self.selectors,self.groups)):
                    sel.clear()
                    for d in group:
                        sel.addItem(d["name"] + "   ·   #" + str(d["index"]))
                    sel.setPlaceholderText("Aygıt seç")
                    previous = self.previous_choices[i]
                    if not previous and self.prefs:
                        previous = self.prefs.value(f"device{i}", "", type=str)
                    matches = [j for j,d in enumerate(group) if self.device_key(d)==previous]
                    sel.setCurrentIndex(matches[0] if len(matches)==1 else -1)
                self.scan_btn.setText("Yenile")
                self.info.setText(("Kaynakları kontrol et ve katılımcılardan izin al." if all(w.currentIndex()>=0 for w in self.selectors)
                    else "Giriş ve çıkışı seç. Kaydı başlatmak için katılımcı onayı gerekli.")
                    if all(self.groups) else (val if isinstance(val,str) else "WASAPI girişi veya çıkışı bulunamadı."))
                self.set_state("idle","Hazır")
                if self.after_scan_hint:
                    self.after_scan_hint = False
                    self.signal("hint",None)
            elif kind == "record" and self.state == "starting":
                self.started = val
                self.set_state("live","KAYITTA",RED)
            elif kind == "peaks":
                for meter,v in zip(self.meters,val):
                    meter.setValue(v)
            elif kind == "closed":
                self.set_state("asr","İşleniyor",ACCENT)
            elif kind == "progress":
                self.info.setText("Kayıt kapalı   /   " + val)
            elif kind == "done":
                self.finish(*val)
        if self.state == "live":
            self.clock.setText(notes.stamp(monotonic()-self.started))


def _windows_identity():
    # Set a stable ID before Qt creates any Windows shell surfaces.
    if sys.platform != "win32":
        return
    import ctypes
    try:
        set_id = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        set_id.argtypes = (ctypes.c_wchar_p,)
        set_id.restype = ctypes.c_long
        set_id("NotTaker.Desktop")
    except (AttributeError, OSError):
        pass  # An unavailable shell API must not prevent local note taking.


def application():
    app = QApplication.instance()
    if app is None:
        _windows_identity()
        app = QApplication(sys.argv)
    icon = QIcon(str(notes.ROOT / "assets" / "not-taker.ico"))
    app.setWindowIcon(icon if not icon.pixmap(16,16).isNull() else QIcon(logo()))
    app.setStyle("Fusion")
    css = (notes.ROOT / "theme.qss").read_text("utf-8")
    app.setStyleSheet(css.replace("url(assets/", "url(" + (notes.ROOT / "assets").as_posix() + "/"))
    app.setFont(QFont("Segoe UI", 10))
    return app
