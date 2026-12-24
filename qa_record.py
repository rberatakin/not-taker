"""End-to-end Qt/recorder smoke test. Only silent byte buffers and demo text."""
import os
import sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.modules["pyaudiowpatch"] = None

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from unittest.mock import patch
import wave

import app
import recorder
import shell_ui
from test_local import DEV, FakeHost


def main():
    qt = app.application()
    assert qt.platformName() == "offscreen"
    real_run = recorder.run
    # FakeHost signals the end of its fixed buffers on this independent event.
    # Only a click on the window's stop button should end the recorder.
    fed = Event()
    host = FakeHost(fed)
    checked = []
    errors = []

    def wait_for(condition, timeout=10):
        end = monotonic() + timeout
        while not condition():
            qt.processEvents()
            if errors or monotonic() >= end:
                raise AssertionError((w.state, w.stage, w.info.text(), errors))
            sleep(.01)

    def fake_asr(paths, progress):
        assert host.closed == [1, 0]
        assert w.stop.is_set()
        for device, path in zip(DEV, paths, strict=True):
            assert path.parent.parent == raw
            with wave.open(str(path), "rb") as source:
                assert source.getnchannels() == 1
                assert source.getframerate() == device["defaultSampleRate"]
                assert source.getnframes() >= device["defaultSampleRate"]
                assert not any(source.readframes(source.getnframes()))
                checked.append(path.name)
        progress("QA")
        return app.DEMO

    expect_keep=False
    def simulate(devices, keep, consent, stop, notify, heartbeat, **kwargs):
        assert devices == DEV and keep==expect_keep and consent
        real_run(devices, keep, consent, stop, notify, heartbeat,
                 base=raw, backend=host, recognize=fake_asr, preflight=lambda: None)

    with (TemporaryDirectory(prefix="synthetic-record-qa-") as td,
          patch.object(recorder, "discover", return_value=([DEV[0]], [DEV[1]])) as discovery,
          patch.object(app.Window, "model_ready", return_value=True),
          patch.object(recorder, "run", side_effect=simulate) as capture,
          patch.object(shell_ui, "ask", return_value=False) as confirm,
          patch.object(app, "ask", return_value=True),
          patch.object(app.QMessageBox, "warning", side_effect=lambda *a: errors.append(str(a[-1])))):
        raw = Path(td) / "raw"
        w = app.Window(monitor=False, home=Path(td) / "home")
        w.show()
        qt.processEvents()
        try:
            w.scan_btn.click()
            wait_for(lambda: w.state == "idle")
            discovery.assert_called_once()
            for sel in w.selectors:
                sel.setCurrentIndex(0)
            assert not w.record.isEnabled() and not w.keep.isChecked()
            w.record.click()
            capture.assert_not_called()
            w.consent.click()
            assert w.record.isEnabled()
            w.record.click()
            confirm.assert_called_once()
            capture.assert_not_called()
            assert not w.consent.isChecked()
            confirm.return_value = True
            w.consent.click()
            w.record.click()
            wait_for(lambda: w.state == "live" and fed.is_set())
            assert w.halt.isVisible() and w.halt.isEnabled() and not w.stop.is_set()
            assert not w.history.isEnabled()
            capture.assert_called_once()
            from PySide6.QtTest import QTest
            assert w.title.isEnabled() and not w.title.isReadOnly()
            QTest.keyClicks(w.title,"Review")
            QTest.keyClicks(w.manual,"Check this")
            qt.processEvents()
            assert w.title.text()=="Review" and w.manual.toPlainText()=="Check this"
            assert w.state=="live" and not w.stop.is_set()
            w.halt.click()
            assert w.stop.is_set()
            wait_for(lambda: w.state == "idle" and w.stage == "choose")
            assert host.opened == [0, 1] and host.closed == [1, 0]
            assert checked == ["mic.wav", "system.wav"] and not list(raw.iterdir())
            assert w.original == app.notes.render(app.DEMO)
            assert not w.audio_id and w.title.text()=="Review"
            assert not w.consent.isChecked() and not errors
            for mode in ("brief", "full", "verbatim"):
                if w.stage == "note":
                    w.kind.click()
                assert w.stage == "choose"
                w.kind_choices[mode].click()
                w.create_btn.click()
                qt.processEvents()
                assert w.stage == "note" and w.mode == mode
                assert w.editor.toPlainText().strip()
            assert len(set(w.variants.values())) == 3
            assert not w.shelf.rows() and w.dirty
            confirm.return_value = False
            assert not w.close() and w.isVisible()
            confirm.return_value = True
            w.new_btn.click()
            assert not w.keep.isChecked()
            expect_keep=True
            fed=Event()
            host=FakeHost(fed)
            checked.clear()
            with (patch.object(app.notes,"STATE",Path(td)),patch.object(app.notes,"RAW",raw),
                  patch.object(app.QDesktopServices,"openUrl",return_value=True) as opened):
                w.keep.click()
                w.consent.click()
                w.record.click()
                wait_for(lambda: w.state=="live" and fed.is_set())
                assert w.keep_requested and "saklanacak" in w.keep_hint.text()
                w.halt.click()
                wait_for(lambda: w.stage=="choose" and w.state=="idle")
                assert w.audio_id and set(app.meeting_links.tracks(w.audio_id))=={"Mikrofon","Sistem"}
                assert checked==["mic.wav","system.wav"] and w.audio_btn.isEnabled()
                w.create_btn.click()
                w.save_btn.click()
                key=w.audio_id
                w.new_btn.click()
                assert not w.audio_id and not w.keep.isChecked()
                w.load_meeting(w.history.item(0))
                assert w.audio_id==key and w.audio_btn.isEnabled()
                opened.assert_not_called()
                assert not errors
            assert w.close() and not w.isVisible()
            assert not errors and sys.modules["pyaudiowpatch"] is None
            print("PASS: consent, start, edit live title and notes, simulated streams, stop, cleanup, "
                  "3 note modes, discard guard, opt-in WAVs linked after history reload. No hardware or live ASR.")
        finally:
            if w.isVisible():
                w.stop.set()
                confirm.return_value = True
                end = monotonic() + 4
                while w.state != "idle" and monotonic() < end:
                    qt.processEvents()
                    sleep(.01)
                w.close()
            qt.processEvents()


if __name__ == "__main__":
    main()