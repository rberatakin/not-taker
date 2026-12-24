"""Synthetic display and export checks. No microphone or playback."""
import os
import unittest

os.environ["QT_QPA_PLATFORM"]="offscreen"
from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from paper import Paper, labelled


NAMES={"Mikrofon":"Ece", "Sistem":"Deniz Kaya"}
RAW="- **00:11 · Mikrofon** Sistem ve Mikrofon aynı anda duyuldu."
TASK="- [ ] **00:15 · Sistem** Taslak hazırlanacak."
BRIEF="- [ ] **00:15** Taslak hazırlanacak."


class LabelsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt=QApplication.instance() or QApplication([])
        assert cls.qt.platformName()=="offscreen"

    def setUp(self):
        self.paper=Paper()
        self.paper.actions=True
        self.paper.resize(720,370)
        self.paper.show()
        self.addCleanup(self.paper.close)

    def click(self,needle):
        self.qt.processEvents()
        cur=self.paper.document().find(needle)
        self.assertFalse(cur.isNull(),needle)
        cur.setPosition(cur.selectionStart()+len(needle)//2)
        QTest.mouseClick(self.paper.viewport(),Qt.LeftButton,pos=self.paper.cursorRect(cur).center())
        self.qt.processEvents()

    def replace(self,word,new):
        self.paper.setReadOnly(False)
        cur=self.paper.document().find(word)
        self.assertFalse(cur.isNull())
        cur.insertText(new)
        self.paper.setReadOnly(True)

    def test_only_markers_change(self):
        plain="Mikrofon · Sistem\nMetin **00:12 · Mikrofon**\n"+BRIEF
        text="\r\n".join([RAW,TASK,plain])
        self.assertEqual(labelled(text,NAMES),text.replace("11 · Mikrofon","11 · Ece")
                         .replace("15 · Sistem","15 · Deniz Kaya"))
        self.assertEqual(labelled(text),text)
        for name in ["",None,"Deniz\n## Başlık","[link]","a"*33,"...","<b>","\u202eY"]:
            self.assertEqual(labelled(RAW,{"Mikrofon":name}),RAW)

    def test_speaker_label_is_not_saved_over_the_source(self):
        p=self.paper
        p.present(RAW,NAMES)
        self.assertIn("00:11 · Ece",p.toPlainText())
        self.assertIn("Sistem ve Mikrofon",p.toPlainText())
        self.assertEqual(p.body(),RAW)
        self.replace("duyuldu","duyulmadı")
        text=RAW.replace("duyuldu","duyulmadı")
        self.assertEqual(p.body(),text)
        p.present(p.body(),{"Mikrofon":"İpek Ak"})
        self.assertIn("00:11 · İpek Ak",p.toPlainText())
        self.assertEqual(p.body(),text)
        p.present(p.body())
        self.assertIn("00:11 · Mikrofon",p.toPlainText())
        self.assertEqual(p.body(),text)

    def test_task_toggle_and_edits_retain_the_channel(self):
        p=self.paper
        p.present(TASK,NAMES)
        self.click("☐")
        self.assertEqual(p.body(),TASK.replace("[ ]","[x]"))
        self.replace("Taslak","Plan")
        updated=TASK.replace("[ ]","[x]").replace("Taslak","Plan")
        self.assertEqual(p.body(),updated)
        self.assertEqual(labelled(p.body(),NAMES),updated.replace("Sistem","Deniz Kaya"))
        p.present(p.body(),NAMES)
        self.click("☑")
        self.assertEqual(p.body(),updated.replace("[x]","[ ]"))

    def test_source_clicks_use_canonical_channel(self):
        p=self.paper
        hits=[]
        p.sourceRequested.connect(hits.append)
        p.present("\n".join([RAW,TASK,BRIEF]),NAMES)
        self.click("00:11")
        self.click("Ece")
        self.click("Deniz Kaya")
        self.click("Sistem ve")
        p.present(BRIEF,NAMES)
        self.click("00:15")
        self.assertEqual(hits,["00:11 · Mikrofon","00:11 · Mikrofon","00:15 · Sistem","00:15"])

    def test_edit_preserves_escaped_markdown(self):
        p=self.paper
        p.present(TASK,NAMES)
        self.replace("Taslak","[Plan]")
        self.assertEqual(p.body(),TASK.replace("Taslak",r"\[Plan\]"))
        self.assertEqual(p.source,TASK)
