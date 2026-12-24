"""Clean checkout tests. No model downloads, microphone or external apps."""
import hashlib
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.modules["pyaudiowpatch"]=None
import app
import notes
import setup_models
import setup_small


class DistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=app.application()
        assert cls.qt.platformName()=="offscreen"

    def test_storage_separation(self):
        self.assertEqual(notes.STATE,Path(os.environ["LOCALAPPDATA"])/"NotTakerBeta05")
        self.assertEqual(notes.LOCAL.parent,notes.STATE)
        self.assertEqual(notes.RAW.parent,notes.STATE)
        self.assertNotEqual(notes.LOCAL,notes.RAW)
        self.assertEqual(notes.MODEL,notes.STATE/"models"/"base")
        self.assertEqual(setup_small.SMALL,notes.STATE/"models"/"small")

    def test_setup_is_explicit_and_pinned(self):
        for key in ("base","small"):
            _,url,files=setup_models.spec(key)
            self.assertRegex(url,r"^https://huggingface\.co/Systran/faster-whisper-(base|small)/resolve/[0-9a-f]{40}/$")
            self.assertEqual(set(files),{"config.json","model.bin","vocabulary.txt","tokenizer.json"})
            for size,digest in files.values():
                self.assertGreater(size,0)
                self.assertRegex(digest,r"^[0-9a-f]{64}$")

    def test_verify_is_offline_and_never_replaces(self):
        with TemporaryDirectory() as temp:
            state=Path(temp)
            demo=state/"models"/"base"
            demo.mkdir(parents=True)
            file=demo/"config.json"
            file.write_bytes(b"foo")
            spec=demo,"https://example.invalid/",{"config.json":(3,hashlib.sha256(b"bar").hexdigest())}
            with (patch.object(notes,"STATE",state),
                  patch.object(setup_models,"spec",return_value=spec),
                  patch.object(setup_models,"download") as network):
                for verify in (False,True):
                    with self.assertRaises(ValueError):
                        setup_models.install("base",verify)
                    self.assertEqual(file.read_bytes(),b"foo")
                file.unlink()
                with self.assertRaises(FileNotFoundError):
                    setup_models.install("base",True)
                network.assert_not_called()

    def test_demo_before_install_with_no_devices(self):
        with (TemporaryDirectory() as temp,
              patch.object(app.speech,"small_installed",return_value=False),
              patch.object(notes,"MODEL",Path(temp)/"missing"),
              patch.object(app.recorder,"run") as capture,
              patch.object(app.recorder,"discover") as discover,
              patch.object(setup_models,"download") as network,
              patch.object(app.QMessageBox,"question",return_value=app.QMessageBox.Yes)):
            w=app.Window(home=Path(temp)/"state",monitor=False)
            w.show()
            self.qt.processEvents()
            try:
                self.assertFalse(w.model_ready())
                self.assertFalse(w.record.isEnabled())
                self.assertFalse(w.watch.isChecked())
                self.assertFalse(w.keep.isChecked() or w.consent.isChecked())
                w.demo_btn.click()
                w.create_btn.click()
                self.assertEqual(w.mode,"brief")
                self.assertIn("Deniz cuma",w.editor.toPlainText())
                self.assertEqual(w.shelf.rows(),[])
                for folder in (notes.ROOT,notes.ROOT/"assets"):
                    with self.assertRaises(ValueError):
                        w.write_output("md",str(folder))
                capture.assert_not_called()
                discover.assert_not_called()
                network.assert_not_called()
            finally:
                w.close()

    def test_only_small_overrides_missing_base_preference(self):
        with (TemporaryDirectory() as tmp,
              patch.object(notes,"MODEL",Path(tmp)/"absent"),
              patch.object(app.speech,"small_installed",return_value=True)):
            prefs=app.QSettings(str(Path(tmp)/"preferences.ini"),app.QSettings.IniFormat)
            prefs.setValue("small",False)
            prefs.sync()
            w=app.Window(home=Path(tmp),monitor=False)
            try:
                self.assertTrue(w.quality.currentData())
                self.assertFalse(w.quality.model().item(1).isEnabled())
                self.assertTrue(w.model_ready())
            finally:
                w.close()

    def test_optional_settings_persist_only_on_apply(self):
        with (TemporaryDirectory() as tmp, patch.object(app.speech,"small_installed",return_value=True),
              patch.object(app.speech,"turbo_installed",return_value=True),
              patch.object(app.speech,"gpu_installed",return_value=True),
              patch.object(setup_models,"download") as network):
            w=app.Window(home=Path(tmp),monitor=False)
            self.assertIs(w.quality.currentData(), True)
            def apply():
                d=self.qt.activeModalWidget()
                d.findChildren(app.QComboBox)[0].setCurrentIndex(3)
                d.accept()
            app.QTimer.singleShot(0,apply)
            w.settings_btn.click()
            self.assertEqual(w.quality.currentData(),"cuda")
            w.close()
            w=app.Window(home=Path(tmp),monitor=False)
            self.assertEqual(w.quality.currentData(),"cuda")
            w.close()
            with patch.object(app.speech,"gpu_installed",return_value=False):
                w=app.Window(home=Path(tmp),monitor=False)
                self.assertIs(w.quality.currentData(),True)
                self.assertFalse(w.quality.model().item(3).isEnabled())
                w.close()
            network.assert_not_called()

    def test_same_second_source_ambiguity(self):
        with TemporaryDirectory() as tmp:
            w=app.Window(home=Path(tmp),monitor=False)
            w.original=notes.render([(23,"Sistem","İlk cümle."),(23,"Mikrofon","İkinci cümle.")])
            sizes=[]
            def inspect():
                d=self.qt.activeModalWidget()
                if d:
                    try:
                        sizes.append(len(d.findChild(app.Paper).extraSelections()))
                    finally:
                        d.reject()
            try:
                app.QTimer.singleShot(0,inspect)
                w.inspect_source("00:23")
                self.assertEqual(sizes,[2])
            finally:
                w.close()

    def test_windows_icon_is_multisize(self):
        with TemporaryDirectory() as tmp:
            window=app.Window(monitor=False,home=Path(tmp))
            try:
                expected={16,24,32,48}
                for icon in (self.qt.windowIcon(),window.windowIcon()):
                    self.assertTrue(expected.issubset({s.width() for s in icon.availableSizes()}))
                    for size in expected:
                        self.assertFalse(icon.pixmap(size,size).isNull())
            finally:
                window.close()

    def test_fresh_main_entry_point(self):
        with TemporaryDirectory() as tmp:
            state=Path(tmp)/"state"
            seen=[]
            def ready():
                windows=[w for w in self.qt.topLevelWidgets() if isinstance(w,app.Window) and w.isVisible()]
                if len(windows)==1:
                    w=windows[0]
                    if w.state=="idle":
                        seen.append((w.stage,w.watch.isChecked(),w.consent.isChecked()))
                        w.close()
                        self.qt.quit()
                        return
                app.QTimer.singleShot(50,ready)
            with (patch.object(notes,"STATE",state),
                  patch.object(notes,"LOCAL",state/"data"),
                  patch.object(notes,"RAW",state/"audio"),
                  patch.object(app.recorder,"discover",return_value=([],[])),
                  patch.object(app.recorder,"run") as capture,
                  patch.object(app.micwatch,"_snapshot") as sessions,
                  patch.object(app.Window,"setup_tray"),
                  patch.object(app.QMessageBox,"information",return_value=app.QMessageBox.Ok)):
                timer=app.QTimer()
                timer.setSingleShot(True)
                timer.timeout.connect(self.qt.quit)
                timer.start(5000)
                app.QTimer.singleShot(90,ready)
                self.assertEqual(app.main(),0)
                timer.stop()
                self.assertEqual(seen,[("capture",False,False)])
                self.assertTrue((notes.LOCAL/"meetings.sqlite3").exists())
                self.assertFalse(notes.RAW.exists())
                self.assertFalse((notes.LOCAL/"v5.lock").exists())
                capture.assert_not_called()
                sessions.assert_not_called()


if __name__=="__main__":
    unittest.main()
