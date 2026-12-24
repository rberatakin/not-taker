"""Offscreen GUI integration. No devices, no real recordings, no real clipboard."""
import os,sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.modules["pyaudiowpatch"]=None
import app
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PySide6.QtGui import QFontDatabase, QImage
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from xml.etree import ElementTree as ET
from zipfile import ZipFile

qt=app.application()
assert qt.platformName()=="offscreen"
for face in ("segoeui.ttf","seguisb.ttf","segoeuib.ttf","consola.ttf","consolab.ttf","seguisym.ttf"):
    QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"])/"Fonts"/face))
root=Path(os.environ["LOCALAPPDATA"])/"NotTakerBeta05QA"
root.mkdir(exist_ok=True,parents=True)
run=root/("ui-"+app.datetime.now().strftime("%Y%m%d-%H%M%S"))
run.mkdir()
dest=run/"examples"
dest.mkdir()
print(run,flush=True)

def snap(name,widget):
    qt.processEvents()
    assert widget.grab().save(str(run/(name+".png")))

def click(b):
    assert b.isEnabled() and b.isVisible(),b.text()
    QTest.mouseClick(b,Qt.LeftButton)
    qt.processEvents()

def modal(b,func):
    completed=[]
    def handle():
        d=qt.activeModalWidget()
        try:
            func(d)
            completed.append(True)
        finally:
            if d and d.isVisible():
                d.reject()
    app.QTimer.singleShot(0,handle)
    click(b)
    assert completed and not errors,errors

def output(fmt):
    def handle(d):
        combo=d.findChild(app.QComboBox)
        combo.setCurrentIndex(combo.findData(fmt))
        assert combo.currentData()==fmt
        if not w.last_export:
            browse=next(x for x in d.findChildren(app.QPushButton) if x.text()=="Klasör seç")
            click(browse)
        submit=next(x for x in d.findChildren(app.QPushButton) if x.text()=="Dışa aktar")
        click(submit)
        assert not d.isVisible()
    modal(w.export_btn,handle)
    file=w.last_export
    assert file.parent==dest and file.suffix=="."+fmt and file.is_file()
    return file

def inspect_prompt(d):
    combo=d.findChild(app.QComboBox)
    preview=d.findChild(app.QPlainTextEdit)
    assert preview.toPlainText()==app.PROMPT
    combo.setCurrentIndex(1)
    assert "yardım istendi" in preview.toPlainText()
    combo.setCurrentIndex(2)
    assert "01:18" in preview.toPlainText()
    d.reject()

def hist():
    item=w.history.item(0)
    pt=w.history.visualItemRect(item).center()
    QTest.mouseClick(w.history.viewport(),Qt.LeftButton,pos=pt)
    qt.processEvents()

errors=[]
with (TemporaryDirectory(dir=run) as temp,
      patch("app.ask",return_value=True) as ask,
      patch("shell_ui.ask",return_value=True),
      patch.object(app.QMessageBox,"warning",side_effect=lambda *a:errors.append(a[-1])),
      patch.object(app.QFileDialog,"getExistingDirectory",return_value=str(dest)) as select):
    home=Path(temp)/"home"
    w=app.Window(monitor=False,home=home)
    assert not w.watch.isChecked()
    assert not w.consent.isChecked() and not w.keep.isChecked()
    w.resize(1130,790)
    w.show()
    snap("01-meeting",w)
    click(w.demo_btn)
    w.date="2026-07-01 09:05"
    w.date_label.setText("01.07.2026    /    09:05")
    assert w.stage=="choose" and not w.shelf.rows()
    snap("02-types",w)
    texts={}
    for key in ("brief","full","verbatim"):
        if w.stage=="note":
            click(w.kind)
        click(w.kind_choices[key])
        click(w.create_btn)
        assert w.mode==key and w.stage=="note" and w.editor.isReadOnly()
        texts[key]=w.editor.toPlainText()
        print(key, len(texts[key]),flush=True)
        assert "## " not in texts[key] and "**" not in texts[key]
        if key=="brief":
            assert "Deniz cuma" in texts[key] and "karar verdik" in texts[key]
            assert "Mobil sürüm" not in texts[key]
            cur=w.editor.document().find("00:23")
            cur.setPosition(cur.selectionStart()+2)
            def source_check():
                d=qt.activeModalWidget()
                if d:
                    raw=d.findChild(app.Paper)
                    if "karar verdik" not in raw.textCursor().selectedText():
                        errors.append("source selection")
                    d.reject()
                else:
                    errors.append("missing source")
            app.QTimer.singleShot(0,source_check)
            QTest.mouseClick(w.editor.viewport(),Qt.LeftButton,pos=w.editor.cursorRect(cur).center())
            qt.processEvents()
            assert not errors,errors
            task=w.editor.document().find("☐")
            task.setPosition(task.selectionStart())
            point=w.editor.cursorRect(task).center()
            QTest.mouseClick(w.editor.viewport(),Qt.LeftButton,pos=point)
            assert "- [x] **00:34**" in w.editor.body()
            QTest.mouseClick(w.editor.viewport(),Qt.LeftButton,pos=point)
            assert "- [ ] **00:34**" in w.editor.body()
            ask.return_value=False
            click(w.save_btn)
            assert w.dirty and not w.shelf.rows()
            ask.return_value=True
        if key=="full":
            assert "Ece, Deniz" in texts[key] and "Mobil sürüm" in texts[key]
            modal(w.ai_btn,inspect_prompt)
            click(w.edit_btn)
            w.editor.moveCursor(app.QTextCursor.End)
            w.editor.insertPlainText(" Ekibin yanıtını bekle.")
            click(w.edit_btn)
            assert "yanıtını bekle" in w.editor.toPlainText()
        if key=="verbatim":
            assert w.variants[key].endswith(app.notes.render(app.DEMO))
            assert texts[key].count("Mikrofon")==4
        click(w.save_btn)
        assert len(w.shelf.rows())==1 and not w.dirty
        snap("03-"+key,w)
        for ext in ("docx","pdf","md"):
            out=output(ext)
            if ext=="docx":
                with ZipFile(out) as f:
                    assert f.testzip() is None
                    body="".join(ET.fromstring(f.read("word/document.xml")).itertext())
                    assert "Deniz cuma" in body and "İlk hafta" in body
                    assert ("yanıtını bekle" in body)==(key=="full")
            if ext=="pdf":
                assert out.read_bytes().startswith(b"%PDF")
            if ext=="md":
                assert out.read_text("utf-8")==w.document()
    assert len(set(texts.values()))==3 and len(texts["brief"])<len(texts["full"])
    assert select.call_count==1 and not errors
    variants=dict(w.variants)
    w.close()
    qt.processEvents()
    w=app.Window(monitor=False,home=home)
    w.resize(1130,775)
    w.show()
    qt.processEvents()
    assert w.history.count()==1 and w.prefs.value("export_folder")==str(dest)
    w.search.setText("ilk hafta")
    hist()
    assert w.stage=="note" and w.variants==variants
    click(w.kind)
    click(w.kind_choices["full"])
    click(w.create_btn)
    assert "yanıtını bekle" in w.editor.toPlainText()
    click(w.new_btn)
    w.manual.setPlainText("Sonuçları inceleyelim. Bu bir öneri.")
    click(w.quick)
    assert not w.kind_choices["verbatim"].isEnabled()
    click(w.create_btn)
    assert "Açık bir karar ifadesi bulunamadı" in w.editor.toPlainText()
    w.close()
    assert not errors,errors
    print("PASS: UI generation, edit, save, 3 modes x 3 formats, confirmation, history reopen, manual, prompt preview.")
