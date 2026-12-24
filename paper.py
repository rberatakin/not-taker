"""A local formatted editor. Source markers live in block properties, not on screen."""
import re
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import (QTextCursor, QTextFormat, QTextCharFormat, QTextBlockFormat,
                           QFont, QColor, QTextOption)
from PySide6.QtWidgets import QTextEdit

KIND = int(QTextFormat.UserProperty)+81
ORIGINAL,DISPLAY,SHOWN=KIND+1,KIND+2,KIND+3
TAG = re.compile(r"^-\s+\*\*(\d+:\d\d\s*·\s*[^*]+)\*\*\s*(.*)$")
MARKER = re.compile(r"^(- (?:\[[ x]\] )?\*\*)(\d{2,}:\d{2}(?: · (Mikrofon|Sistem))?)(\*\*)",re.M)


def _speaker(marker, names):
    source=marker[3]
    if not source or not isinstance(names,dict):
        return marker[2]
    name=names.get(source)
    if not isinstance(name,str) or len(name)>32 or not any(c.isalnum() for c in name):
        return marker[2]
    if any(not c.isalnum() and c not in " -.'’" for c in name):
        return marker[2]
    return marker[2][:-len(source)]+" ".join(name.split())


def labelled(text, names=None):
    """Label only generated Markdown time/channel headers, never spoken words."""
    if not names:
        return text
    return MARKER.sub(lambda m: m[1]+_speaker(m,names)+m[4],text)


def stylized(size, color, bold=False):
    fmt=QTextCharFormat()
    fmt.setFontFamilies(["Segoe UI"])
    fmt.setFontPointSize(size)
    fmt.setForeground(QColor(color))
    fmt.setFontWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return fmt


def clean(text):
    return re.sub(r"\\([\\\[\]<>*_#~!|\x60])",r"\1",text)


class Paper(QTextEdit):
    sourceRequested = Signal(str)
    def __init__(self):
        super().__init__()
        self.setAcceptRichText(False)
        self.setAcceptDrops(False)
        self.setReadOnly(True)
        self.setTabChangesFocus(True)
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.setObjectName("paper")
        self.document().setDocumentMargin(7)
        self.source = ""
        self.actions=False
        self.viewport().setMouseTracking(True)

    def action_at(self,point):
        if not self.actions or not self.isReadOnly():
            return None
        cursor=self.cursorForPosition(point)
        row=cursor.block().text()
        pos=cursor.positionInBlock()
        if row.startswith(("☐ ","☑ ")) and pos<=1:
            return "task",cursor
        fmt=cursor.blockFormat()
        shown=fmt.property(SHOWN)
        offset=3 if row.startswith(("☐  ","☑  ","•  ")) else 0
        if shown and row.startswith(shown,offset):
            # Qt cursor positions count UTF-16 units.
            if offset<=pos<=offset+len(shown.encode("utf-16-le"))//2:
                return "source",MARKER.match(fmt.property(ORIGINAL))[2]
        return None

    def mouseMoveEvent(self,event):
        action=self.action_at(event.position().toPoint())
        self.viewport().setCursor(Qt.PointingHandCursor if action else Qt.IBeamCursor)
        super().mouseMoveEvent(event)

    def mousePressEvent(self,event):
        action=self.action_at(event.position().toPoint()) if event.button()==Qt.LeftButton else None
        if not action:
            return super().mousePressEvent(event)
        key,data=action
        if key=="task":
            data.movePosition(QTextCursor.StartOfBlock)
            data.movePosition(QTextCursor.NextCharacter,QTextCursor.KeepAnchor)
            data.insertText("☑" if data.selectedText()=="☐" else "☐")
            self.document().setModified(True)
        else:
            self.sourceRequested.emit(data)
        event.accept()

    def present(self, text, names=None):
        self.source=text
        self.setReadOnly(True)
        self.setUndoRedoEnabled(False)
        self.clear()
        cursor=self.textCursor()
        cursor.beginEditBlock()
        first=True
        for row in text.splitlines():
            row=row.strip()
            if not row:
                continue
            style=stylized(11.5,"#E4E5ED")
            fmt=QTextBlockFormat()
            fmt.setProperty(ORIGINAL,row)
            marker=MARKER.match(row)
            if marker:
                shown=_speaker(marker,names)
                fmt.setProperty(SHOWN,shown)
                row=marker[1]+shown+marker[4]+row[marker.end():]
            fmt.setBottomMargin(7)
            fmt.setLineHeight(128,1)
            kind=""
            tag=TAG.match(row)
            if row.startswith(("## ","### ")):
                kind=row.split(" ",1)[0]+" "
                row=row[len(kind):]
                fmt.setTopMargin(0 if first else 11)
                style=stylized(13.5,"#C5B4FF",True)
            elif tag:
                kind="speech"
            elif row.startswith("- [ ] "):
                kind="- [ ] "
                row="☐  "+row[6:]
            elif row.startswith("- [x] "):
                kind="- [x] "
                row="☑  "+row[6:]
            elif row.startswith("- "):
                kind="- "
                row="•  "+row[2:]
            elif row.startswith("_") and row.endswith("_"):
                row=row.strip("_")
            fmt.setProperty(KIND,kind)
            if first:
                cursor.setBlockFormat(fmt)
                first=False
            else:
                cursor.insertBlock(fmt)
            if tag:
                cursor.insertText(tag[1]+"   ",stylized(10,"#78DEC7",True))
                cursor.insertText(clean(tag[2]),style)
            else:
                for part in re.split(r"(\*\*[^*]+\*\*|\b\d{2}:\d{2}\b)",row):
                    if part.startswith("**") and part.endswith("**"):
                        cursor.insertText(part[2:-2],stylized(11,"#D5C6FF",True))
                    elif re.fullmatch(r"\d{2}:\d{2}",part):
                        cursor.insertText(part,stylized(10,"#78DEC7",True))
                    else:
                        cursor.insertText(clean(part),style)
            block_format=cursor.blockFormat()
            block_format.setProperty(DISPLAY,cursor.block().text())
            cursor.setBlockFormat(block_format)
        cursor.endEditBlock()
        self.setUndoRedoEnabled(True)
        self.moveCursor(QTextCursor.Start)
        self.document().setModified(False)

    def body(self):
        if not self.document().isModified():
            return self.source
        block=self.document().begin()
        lines=[]
        while block.isValid():
            row=block.text().strip()
            kind=block.blockFormat().property(KIND) or ""
            original=block.blockFormat().property(ORIGINAL) or ""
            display=block.blockFormat().property(DISPLAY) or ""
            shown=block.blockFormat().property(SHOWN) or ""
            task=row.startswith(("☐ ","☑ "))
            contents=row[1:].lstrip() if task or row.startswith("• ") else row
            if row and row==display:
                row=original
            elif row.startswith(("☐ ","☑ ")) and row[1:]==display[1:] and original.startswith(("- [ ] ","- [x] ")):
                row=("- [x] " if row.startswith("☑") else "- [ ] ")+original[6:]
            elif shown and contents.startswith(shown):
                prefix=("- [x] " if row.startswith("☑") else "- [ ] ") if task else "- "
                body=contents[len(shown):].lstrip()
                row=prefix+"**"+MARKER.match(original)[2]+"** "+re.sub(r"([\\\[\]<>*_#~!|\x60])",r"\\\1",body)
            elif kind=="speech":
                head,sep,body=row.partition("   ")
                if sep and re.match(r"^\d+:\d\d\s*·",head):
                    row="- **"+head+"** "+re.sub(r"([\\\[\]<>*_#~!|\x60])",r"\\\1",body)
            elif kind in ("## ","### ") and row:
                row=kind+row
            elif row.startswith(("☐ ","☑ ","• ")):
                row={"☐":"- [ ] ","☑":"- [x] ","•":"- "}[row[0]]+row[1:].strip()
            if row.startswith(("## ","### ")) and lines and lines[-1]:
                lines.append("")
            lines.append(row)
            block=block.next()
        return "\n".join(lines).strip()
