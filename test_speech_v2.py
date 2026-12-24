"""Speech tests. No sound device access, playback or user recordings."""
import hashlib
import io
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
import wave

import speech_v2 as asr


class SpeechTests(unittest.TestCase):
    def test_opt_in_glossary(self):
        before = "VJ Studio Code ve Git Hub, Chat GPT'de not takır."
        self.assertEqual(asr.correct_terms(before, ""), before)
        self.assertEqual(asr.correct_terms(before, "VS Code; ChatGPT"),
                         "VS Code ve Git Hub, ChatGPT'de not takır.")
        self.assertEqual(asr.correct_terms(before, asr.DEFAULT_GLOSSARY),
                         "VS Code ve GitHub, ChatGPT'de Not Taker.")
        self.assertTrue(before.startswith("VJ"))

    def test_boundaries(self):
        text = ("Proses veya data. Notionist GitHubTools github.com foo@github "
                "https://github.com/org [github](url) [[github]] \x60github\x60")
        self.assertEqual(asr.correct_terms(text, asr.DEFAULT_GLOSSARY), text)

    def test_custom_terms_are_hints_only(self):
        self.assertEqual(asr.correct_terms("ANALİZ.", "analiz, ANALİZ"), "ANALİZ.")
        words = asr._terms("software; Software, <|startoftranscript|>, API,\nChat GPT")
        self.assertEqual(list(words.values()), ["software", "API", "Chat GPT"])
        self.assertLessEqual(len(asr._terms(",".join(str(i) for i in range(100)))), 20)

    def test_decoding_modes(self):
        backend = Mock()
        asr._Decoder(backend, True, "Notion, data").transcribe([], language="tr", beam_size=1)
        options = backend.transcribe.call_args.kwargs
        self.assertEqual(options["language"], "tr")
        self.assertEqual(options["task"], "transcribe")
        self.assertEqual(options["beam_size"], 4)
        self.assertEqual(options["hotwords"], "Notion, data")
        asr._Decoder(backend, False, "").transcribe([], language="auto")
        options = backend.transcribe.call_args.kwargs
        self.assertIsNone(options["language"])
        self.assertTrue(options["multilingual"])
        self.assertIsNone(options["hotwords"])
        self.assertEqual(options["beam_size"], 3)

    def test_missing_small_no_implicit_download(self):
        with patch.object(asr, "small_installed", return_value=False):
            with self.assertRaises(FileNotFoundError):
                asr.verify_model()

    def test_turbo_requires_explicit_download(self):
        import setup_models
        with patch.object(setup_models, "install") as install, patch.object(asr, "prepare_gpu") as gpu:
            asr.verify_model("turbo")
            install.assert_called_once_with("turbo", verify_only=True)
            gpu.assert_not_called()
            asr.verify_model("cuda")
            gpu.assert_called_once_with()
        with patch.object(asr, "gpu_installed", return_value=False):
            with self.assertRaises(RuntimeError):
                asr.prepare_gpu()
        with self.assertRaises(ValueError):
            asr.verify_model("unknown")

    def test_no_partial_channel_duplicates_when_cuda_fails(self):
        output = [[(1, "Mikrofon", "GPU")], RuntimeError("busy"),
                  [(1, "Mikrofon", "Bir")], [(2, "Sistem", "İki")]]
        events = []
        with (patch.object(asr, "verify_model"), patch.object(asr, "load_verified") as load,
              patch.object(asr.notes, "decode", side_effect=output) as decode):
            result = asr.transcribe(["mic", "sys"], quality="cuda", progress=events.append)
            self.assertEqual(result, [(1, "Mikrofon", "Bir"), (2, "Sistem", "İki")])
            self.assertEqual([a.args[0] for a in load.call_args_list], ["cuda", "turbo"])
            self.assertEqual(decode.call_count, 4)
            self.assertTrue(any("CPU" in e for e in events))

    def test_optional_small_reference(self):
        sample = asr.notes.STATE / "samples" / "sample-en.flac"
        if not asr.small_installed() or not sample.exists():
            self.skipTest("Optional small model and SYSTRAN fixture are required")
        expected = "63a4b1e4c1dc655ac70961ffbf518acd249df237e5a0152faae9a4a836949715"
        self.assertEqual(hashlib.sha256(sample.read_bytes()).hexdigest(), expected)
        from faster_whisper.audio import decode_audio
        import numpy as np
        samples = decode_audio(str(sample), sampling_rate=16000)
        pcm = np.clip(samples * 32768, -32768, 32767).astype("<i2").tobytes()
        reader = wave.open

        def stream(path, mode):
            if mode != "rb":
                return reader(path, mode)
            self.assertIn(path, ("fixture", "empty"))
            buf = io.BytesIO()
            with reader(buf, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(pcm if path == "fixture" else bytes(32000))
            buf.seek(0)
            return reader(buf, mode)

        with patch("wave.open", side_effect=stream):
            result = asr.transcribe(["fixture", "empty"], language="en",
                                    quality=True, glossary="Americans, country")
        text = " ".join(line[2] for line in result).lower()
        self.assertTrue(all(row[1] == asr.notes.TRACKS[0] for row in result))
        self.assertIn("fellow americans", text)
        self.assertIn("your country", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
