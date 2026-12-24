"""No hardware or live meeting. Tests pass fake host and temporary storage only."""
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import sys
sys.modules["pyaudiowpatch"] = None  # Hardware backend never accessible in this test process.
from threading import Event
from time import monotonic
import wave

import notes
import recorder
import app

DEV = [dict(name="fake mic", index=0, hostApi=2, maxInputChannels=1,
            defaultSampleRate=16000, isLoopbackDevice=False),
       dict(name="fake loop", index=1, hostApi=2, maxInputChannels=2,
            defaultSampleRate=48000, isLoopbackDevice=True)]


class FakeHost:
    paInt16, paComplete, paAbort, paContinue = 8, 1, 2, 0

    def __init__(self, stop):
        self.stop = stop
        self.opened, self.closed = [], []
        self.fail = None
        self.pending = [bytes(32000), bytes(192000)]
        self.frames = [16000, 48000]

    def PyAudio(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def get_device_info_by_index(self, i):
        return DEV[i]

    def open(self, **kwargs):
        i = kwargs["input_device_index"]
        assert kwargs["input"] and kwargs["start"] is False
        if i == self.fail:
            raise OSError("test open failure")
        self.opened.append(i)
        host = self

        class FakeStream:
            def start_stream(self):
                data, frames = host.pending[i], host.frames[i]
                chunk = 4096
                for pos in range(0, frames, chunk):
                    width = 2 * kwargs["channels"]
                    kwargs["stream_callback"](data[pos*width:(pos+chunk)*width],
                                               min(chunk, frames-pos), {}, 0)
                if i == 1:
                    host.stop.set()

            def close(self):
                host.closed.append(i)

            def is_active(self):
                return True
        return FakeStream()


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.stop = Event()
        self.host = FakeHost(self.stop)
        self.events = []


    def process(self, consent=True, keep=False, recognize=None, preflight=lambda: None):
        def fake_asr(paths, **kwargs):
            self.assertEqual(self.host.closed, [1, 0])
            for i, path in enumerate(paths):
                with wave.open(str(path), "rb") as w:
                    self.assertEqual(w.getnchannels(), 1)
                    self.assertEqual(w.getframerate(), DEV[i]["defaultSampleRate"])
            return [(8, "Sistem", "Yarın kontrol."), (1, "Mikrofon", "Merhaba!")]
        recorder.run(DEV, keep, consent, self.stop, lambda *msg: self.events.append(msg),
                     monotonic, backend=self.host, base=self.base,
                     preflight=preflight, recognize=recognize or fake_asr)
        self.assertEqual(self.events[-1][0], "done")
        return self.events[-1][1]

    def test_no_consent(self):
        self.assertTrue(self.process(False)[1])
        self.assertEqual(self.host.opened, [])

    def test_missing_model_never_opens(self):
        self.assertTrue(self.process(preflight=lambda: notes.verify_model(self.base))[1])
        self.assertFalse(self.host.opened)

    def test_second_device_failure_closes_first(self):
        self.host.fail = 1
        self.assertTrue(self.process()[1])
        self.assertEqual(self.host.closed, [0])
        self.assertFalse(list(self.base.iterdir()))

    def test_different_rates_order_and_cleanup(self):
        text, warn, kept = self.process()
        self.assertFalse(warn or kept)
        self.assertLess(text.index("Mikrofon"), text.index("Sistem"))
        self.assertFalse(list(self.base.iterdir()))

    def test_no_system_frames(self):
        self.host.frames[1] = 0
        self.host.pending[1] = b""
        def mono(paths, **kwargs):
            with wave.open(str(paths[1]), "rb") as stream:
                self.assertEqual(stream.getnframes(), 0)
            return [(1, "Mikrofon", "Merhaba")]
        text, warn, kept = self.process(recognize=mono)
        self.assertIn("Mikrofon", text)
        self.assertNotIn("Sistem", text)
        self.assertIn("Sistem kanalından hiç veri gelmedi", " ".join(warn))
        self.assertFalse(kept or list(self.base.iterdir()))

    def test_asr_failure_deletes(self):
        text, warn, kept = self.process(recognize=Mock(side_effect=RuntimeError("no asr")))
        self.assertTrue(warn)
        self.assertFalse(kept or list(self.base.iterdir()))

    def test_keep_and_explicit_cleanup(self):
        text, warn, path = self.process(keep=True)
        self.assertFalse(warn)
        self.assertEqual(len(list(Path(path).glob("*.wav"))), 2)
        notes.remove_session(Path(path))
        self.assertFalse(list(self.base.iterdir()))

    def test_overflow_stops(self):
        engine = recorder.Streams(self.host, self.host, DEV, self.stop)
        engine.queue.maxsize = 1
        cb = engine.callback(0)
        cb(bytes(2), 1, {}, 0)
        self.assertEqual(cb(bytes(2), 1, {}, 0)[1], self.host.paAbort)
        self.assertTrue(self.stop.is_set())

    def test_close_and_double_stop(self):
        w = Mock(state="live", stop=self.stop)
        w.end.side_effect = lambda: app.Window.end(w)
        app.Window.closeEvent(w, Mock())
        app.Window.end(w)
        self.assertTrue(self.stop.is_set())
        self.assertEqual(w.end.call_count, 1)

    def test_early_cancel(self):
        self.stop.set()
        self.process()
        self.assertFalse(self.host.opened)

    def test_minimize(self):
        w = Mock(state="live")
        w.isMinimized.return_value = True
        app.Window.check_visibility(w)
        w.end.assert_called_once()

    def test_markdown_utf8_collision(self):
        folder = self.base / "kişisel"
        folder.mkdir()
        now = datetime(2026, 12, 24, 19, 30)
        text = notes.header("Örnek görüşme", now) + notes.render([(2, "Sistem", "İş sağlığı [[test]]")])
        self.assertIn("## Kararlar", text)
        self.assertNotIn("{{", text)
        self.assertNotIn("[[test]]", text)
        p = notes.save(folder, text, now, root=self.base)
        with self.assertRaises(FileExistsError):
            notes.save(folder, "silme", now, root=self.base)
        self.assertEqual(p.read_text("utf-8").strip(), text.strip())

    def test_restricted_destination(self):
        for name in ("İş ve Projeler", "OneDrive", "Şirket", ".obsidian"):
            folder = self.base / name
            folder.mkdir()
            with self.assertRaises(ValueError):
                notes.save(folder, "örnek", root=self.base)
        with self.assertRaises(ValueError):
            notes.save(self.base.parent, "örnek", root=self.base)

    def test_template_no_embedded_audio(self):
        self.assertNotIn(".wav", notes.header("Test", datetime.now()))

    @unittest.skipUnless((notes.MODEL/"model.bin").is_file(),"Base model optional")
    def test_silent_input(self):
        output, warnings, kept = self.process(recognize=notes.transcribe)
        self.assertFalse(warnings)
        self.assertIn("algılanmadı", output)

    @unittest.skipUnless((notes.MODEL/"model.bin").is_file() and (notes.STATE/"samples"/"sample-en.flac").is_file(),"Optional public fixture and Base model")
    def test_real_offline_asr_from_fixture_two_inputs(self):
        import hashlib
        fixture=notes.STATE/"samples"/"sample-en.flac"
        self.assertEqual(hashlib.sha256(fixture.read_bytes()).hexdigest(), "63a4b1e4c1dc655ac70961ffbf518acd249df237e5a0152faae9a4a836949715")
        import numpy as np
        from faster_whisper.audio import decode_audio
        for i in range(2):
            a = decode_audio(str(fixture), sampling_rate=self.host.frames[i])
            a = np.clip(a * 32768, -32768, 32767).astype("<i2")
            self.host.frames[i] = len(a)
            self.host.pending[i] = (a if i == 0 else np.repeat(a, 2)).tobytes()
        def example(paths, **kw):
            return notes.transcribe(paths, language="en", **kw)
        output, warn, kept = self.process(recognize=example)
        self.assertFalse(warn or kept)
        self.assertGreaterEqual(output.lower().count("your country"), 2)
        for tag in notes.TRACKS:
            self.assertIn(tag, output)
        self.assertFalse(list(self.base.iterdir()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
