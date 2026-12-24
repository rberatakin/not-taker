"""Synthetic option, history and attachment tests. Never open a file, device or URL."""
import os,sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.modules["pyaudiowpatch"]=None
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
import app,notes,links_ui,meeting_links


class AttachmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=app.application()
        assert cls.qt.platformName()=="offscreen"

    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        root=self.base/"testdata"
        self.enterContext(patch.object(notes,"STATE",root))
        self.enterContext(patch.object(notes,"RAW",root/"audio"))
        self.enterContext(patch.object(notes,"LOCAL",root/"data"))
        self.enterContext(patch.object(app,"ask",return_value=True))
        self.enterContext(patch("shell_ui.ask",return_value=True))
        self.launch=self.enterContext(patch.object(app.QDesktopServices,"openUrl",return_value=True))
        self.key="20260701-090500-123456789abc"
        self.folder=notes.RAW/self.key
        self.folder.mkdir(parents=True)
        self.audio=self.folder/"mic.wav"
        self.audio.write_bytes(bytes(88))
        self.session()

    def session(self):
        self.w=app.Window(monitor=False,home=notes.LOCAL)
        self.w.show()
        self.qt.processEvents()

    def tearDown(self):
        self.w.close()
        self.qt.processEvents()

    def generate(self,keep=True):
        self.w.keep_requested=keep
        self.w.finish(notes.render(app.DEMO),[],str(self.folder))
        self.w.kind_choices["full"].click()
        self.w.create_btn.click()
        self.qt.processEvents()

    def interact(self,button,handler):
        errors=[]
        def run():
            d=self.qt.activeModalWidget()
            try:
                handler(d)
            except BaseException as e:
                errors.append(e)
            finally:
                if d and d.isVisible():
                    d.reject()
        app.QTimer.singleShot(0,run)
        button.click()
        if errors:
            raise errors[0]

    def test_reopen_saved_recording_and_detect_missing_file(self):
        self.generate()
        w=self.w
        self.assertTrue(w.audio_btn.isEnabled())
        w.save_btn.click()
        record=w.shelf.get(w.uid)
        self.assertEqual(record["audio_id"],self.key)
        self.assertNotIn(str(self.base),str(record))
        w.close()
        self.session()
        w=self.w
        w.load_meeting(w.history.item(0))
        self.assertTrue(w.audio_btn.isEnabled())
        self.launch.assert_not_called()
        def pick(d):
            items=d.findChildren(app.QPushButton)
            self.assertFalse(next(b for b in items if b.text().startswith("Sistem")).isEnabled())
            next(b for b in items if b.text()=="Mikrofon").click()
        self.interact(w.audio_btn,pick)
        self.assertEqual(Path(self.launch.call_args.args[0].toLocalFile()),self.audio)
        w.folder_btn.click()
        self.assertEqual(Path(self.launch.call_args.args[0].toLocalFile()),self.folder)
        self.audio.unlink()
        w.open_audio()
        self.assertFalse(w.audio_btn.isEnabled())
        self.assertIn("bulunamadı",w.audio_status.text())
        self.assertEqual(self.launch.call_count,2)
        w.notes_btn.click()
        self.assertTrue(w.rail.isHidden())

    def test_unrequested_retention_never_builds_history_link(self):
        self.generate(False)
        self.assertEqual(self.w.audio_id,"")
        self.assertFalse(self.w.audio_btn.isEnabled())
        self.w.save_btn.click()
        self.assertFalse(self.w.shelf.get(self.w.uid)["audio_id"])
        self.w.reset(self.w.shelf.get(self.w.uid))
        self.assertIn("Geçici dosyalar",self.w.audio_status.text())
        self.assertTrue(self.audio.exists())
        self.launch.assert_not_called()

    def test_channels_relabel_only_selected_view_and_preserve_source(self):
        self.generate()
        w=self.w
        self.assertNotIn("00:23", w.document())
        w.kind.click()
        w.kind_choices["verbatim"].click()
        w.create_btn.click()
        def name(d):
            fields=d.findChildren(app.QLineEdit)
            fields[0].setText("Ece")
            fields[1].setText("Tasarım ekibi")
            next(b for b in d.findChildren(app.QPushButton) if b.text()=="Uygula").click()
        self.interact(w.speakers,name)
        self.assertIn("00:23 · Ece",w.editor.toPlainText())
        self.assertIn("00:34 · Tasarım ekibi",w.document())
        self.assertEqual(w.original,notes.render(app.DEMO))
        self.assertIn("00:23 · Mikrofon",w.variants["verbatim"])
        w.save_btn.click()
        saved=w.shelf.get(w.uid)
        self.assertEqual(saved["aliases"]["Mikrofon"],"Ece")
        w.reset(saved)
        out=w.write_output("docx",self.base)
        with ZipFile(out) as data:
            text=data.read("word/document.xml").decode("utf8")
            self.assertIn("Tasarım ekibi",text)
            self.assertNotIn("Mikrofon",text)
        self.assertNotIn(str(self.base),w.document())
        self.assertEqual(w.shelf.get(w.uid)["export_dir"],str(self.base))
        w.reset(w.shelf.get(w.uid))
        w.folder_btn.click()
        self.assertEqual(Path(self.launch.call_args.args[0].toLocalFile()),self.base)

    def test_unreadable_audio_directory_is_not_reported_empty(self):
        def examine(d):
            msg=d.findChild(app.QListWidget).item(0).text()
            self.assertIn("erişilemiyor",msg)
        with patch.object(links_ui,"raw_sessions",side_effect=PermissionError()):
            self.interact(self.w.recordings_btn,examine)
        self.launch.assert_not_called()

    def test_unsafe_or_empty_attachments(self):
        for invalid in ("..","../"+self.key,"X:",str(self.folder),"",None):
            self.assertFalse(meeting_links.tracks(invalid))
        self.assertFalse(meeting_links.session_key(self.base/self.key))
        self.audio.write_bytes(bytes(44))
        self.assertFalse(meeting_links.tracks(self.key))
        self.assertFalse(meeting_links.previous_folder(str(notes.STATE)))
        self.assertFalse(meeting_links.previous_folder(".."))
        self.launch.assert_not_called()

    def test_export_remembers_meeting_folder_and_does_not_fall_back_if_missing(self):
        w=self.w
        one=self.base/"one"
        two=self.base/"two"
        one.mkdir()
        two.mkdir()
        w.demo_btn.click()
        w.create_btn.click()
        w.save_btn.click()
        key=w.uid
        out=w.write_output("md",one)
        w.new_btn.click()
        w.demo_btn.click()
        w.create_btn.click()
        w.write_output("pdf",two)
        w.reset(w.shelf.get(key))
        self.assertEqual(w.export_destination(),str(one))
        out.unlink()
        one.rmdir()
        self.assertEqual(w.export_destination(),"")
        self.assertEqual(w.prefs.value("export_folder"),str(two))

    def test_support_is_user_initiated_and_disabled_while_busy(self):
        w=self.w
        self.launch.assert_not_called()
        self.assertTrue(w.support_btn.isVisible())
        self.assertFalse(w.support_btn.autoDefault())
        w.resize(1130,790)
        self.qt.processEvents()
        self.assertEqual(w.support_btn.text(),"Buy me a coffee")
        self.assertFalse(w.support_btn.icon().isNull())
        try:
            for busy in ("scan","starting","live","stopping","asr"):
                w.state=busy
                w.controls()
                self.assertFalse(w.support_btn.isEnabled())
                w.support_btn.click()
            self.launch.assert_not_called()
        finally:
            w.state="idle"
            w.controls()
        w.resize(880,600)
        self.qt.processEvents()
        self.assertEqual(w.support_btn.text(),"")
        self.assertIn("Buy me a coffee",w.support_btn.accessibleName())
        w.support_btn.click()
        self.launch.assert_called_once()
        self.assertEqual(self.launch.call_args.args[0].toString(),links_ui.SUPPORT)

    def test_settings_folder_and_optional_support(self):
        w=self.w
        self.launch.assert_not_called()
        def settings(d):
            buttons=d.findChildren(app.QPushButton)
            with patch.object(app.QFileDialog,"getExistingDirectory",return_value=str(self.base)):
                next(b for b in buttons if b.text()=="Değiştir").click()
            self.launch.assert_not_called()
            next(b for b in buttons if b.text()=="Buy me a coffee").click()
            next(b for b in buttons if b.text()=="Uygula").click()
        self.interact(w.settings_btn,settings)
        self.launch.assert_called_once()
        self.assertEqual(self.launch.call_args.args[0].toString(),links_ui.SUPPORT)
        self.assertEqual(w.prefs.value("export_folder"),str(self.base))

    def test_saving_a_note_does_not_store_audio_by_default(self):
        w=self.w
        self.assertFalse(w.keep.isChecked())
        self.assertIn("saklanmayacak",w.keep_hint.text())
        w.demo_btn.click()
        w.create_btn.click()
        w.save_btn.click()
        self.assertFalse(w.shelf.get(w.uid)["audio_id"])
        self.assertFalse(w.audio_btn.isEnabled())
        self.launch.assert_not_called()


if __name__=="__main__":
    unittest.main()
