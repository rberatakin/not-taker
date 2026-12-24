"""Local regression checks with synthetic decoder results. No audio devices."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock,patch
from tempfile import TemporaryDirectory
from pathlib import Path
import wave
import numpy as np

from asr_guard import checked_rows, suspicious, PREFIX
import minutes
import notes
import speech_v2


def part(text, start=0, end=2, score=-.3):
    return SimpleNamespace(start=start,end=end,text=text,avg_logprob=score,
                           no_speech_prob=.01,compression_ratio=1.1)


class GuardTests(TestCase):
    def setUp(self):
        self.audio=np.full(16000*6,.05,dtype=np.float32)
        self.loop=part("Örnek terim, "*52,2,6)
        self.backend=Mock()
        self.retry=Mock()

    def run_rows(self, parts):
        return list(checked_rows(parts,self.audio,"tr",self.backend,self.retry))

    def test_emphasis_and_ordinary_reuse(self):
        text="Evet, evet. Önce kontrol edelim. Evet. Tekrar kontrol edelim."
        self.assertEqual(self.run_rows([part(text)]),[(0,text)])
        self.backend.transcribe.assert_not_called()

    def test_cross_segment_and_gaps(self):
        parts=[part("ANA ekran.",i,i+1) for i in range(6)]
        self.assertEqual(suspicious(parts),set(range(6)))
        parts=[part("Ana ekran",i*5,i*5+1) for i in range(8)]
        self.assertFalse(suspicious(parts))

    def test_single_and_long_phrases(self):
        self.assertTrue(suspicious([part("Peki. "*18)]))
        self.assertTrue(suspicious([part("Gelecek hafta tekrar bakmak için toplanalım. "*5)]))

    def test_marked_recovery_time_and_no_context(self):
        self.backend.transcribe.return_value=([part("Taslak hazır.",.5,2)],None)
        rows=self.run_rows([part("Giriş."),self.loop])
        self.assertEqual(rows[0],(0,"Giriş."))
        self.assertEqual(rows[1][0],2.5)
        self.assertTrue(rows[1][1].startswith(PREFIX))
        self.assertIn("Taslak hazır.",rows[1][1])
        self.backend.transcribe.assert_called_once()
        self.retry.assert_called_once_with(2)
        args,kwargs=self.backend.transcribe.call_args
        self.assertEqual(len(args[0]),4*16000)
        self.assertIsNone(kwargs["hotwords"])
        self.assertFalse(kwargs["condition_on_previous_text"])
        self.assertEqual(kwargs["beam_size"],5)
        self.assertEqual(kwargs["language"],"tr")

    def test_marked_passage_cannot_become_a_decision(self):
        self.backend.transcribe.return_value=([part("Satın almaya karar verdik.")],None)
        rows=self.run_rows([self.loop])
        transcript=notes.render([(t,"Mikrofon",text) for t,text in rows])
        for mode in ("full","brief"):
            view=minutes.generate(mode,transcript)
            self.assertIn("Ses kontrolü gerekli",view)
            self.assertNotIn("00:02",view)
            self.assertIn("00:02",minutes.generate("verbatim",transcript))
            self.assertNotIn("karar verdik",view)
            self.assertNotIn("Konuşma algılanmadı",view)
        self.assertIn("karar verdik",minutes.generate("verbatim",transcript))

    def test_no_retry_recursion_or_silent_loss(self):
        for response in ([],[self.loop],[part("Gelir.",score=-2)]):
            self.backend.transcribe.return_value=(response,None)
            rows=self.run_rows([self.loop])
            self.assertEqual(len(rows),1)
            self.assertIn("çözümlenemedi",rows[0][1])
            self.assertNotIn("Örnek terim",rows[0][1])
        self.assertEqual(self.backend.transcribe.call_count,3)

    def test_decoder_failure_retains_neighbours(self):
        self.backend.transcribe.side_effect=RuntimeError("decode")
        rows=self.run_rows([part("Başlangıç."),part("Bitti. "*20,2,4),part("Son.",4,6)])
        self.assertEqual([r[0] for r in rows],[0,2,4])
        self.assertIn(PREFIX,rows[1][1])
        self.assertEqual(rows[2][1],"Son.")

    def test_silence_never_fills_in_speech(self):
        self.audio.fill(0)
        self.assertIn(PREFIX,self.run_rows([self.loop])[0][1])
        self.backend.transcribe.assert_not_called()

    def test_actual_decode_adapter_strips_custom_hints_on_retry(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"test.wav"
            with wave.open(str(path),"wb") as f:
                f.setparams((1,2,16000,0,"NONE","NONE"))
                f.writeframes((self.audio*32767).astype("<i2").tobytes())
            self.backend.transcribe.side_effect=[([self.loop],None),([part("Sonuç.")],None)]
            decoder=speech_v2._Decoder(self.backend,False,"Terim")
            rows=notes.decode(decoder,path,"Sistem","tr",lambda _:None)
            self.assertEqual(rows[0][:2],(2,"Sistem"))
            self.assertIn("Yeniden çözümlendi",rows[0][2])
            self.assertEqual([c.kwargs["hotwords"] for c in self.backend.transcribe.call_args_list],
                             ["Terim",None])
