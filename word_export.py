"""Export the edited Not Taker Markdown subset as an offline, editable DOCX."""
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from pathlib import Path
import re
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006/"
_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml."
_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
_TRANSCRIPT = re.compile(r"^[-*]\s+\*\*(\d+:\d{2}(?::\d{2})?)\s*[·|]\s*([^*]+)\*\*\s*(.*)$")
_INVALID = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _styles():
    def style(key, name, size, color, before=0, heading=None, bold=False):
        default = ' w:default="1"' if key == "Normal" else ""
        base = "" if default else '<w:basedOn w:val="Normal"/>'
        keep = '<w:keepNext/><w:keepLines/>' if heading is not None else ""
        level = f'<w:outlineLvl w:val="{heading}"/>' if heading in (0, 1) else ""
        weight = "<w:b/>" if bold else ""
        return (
            f'<w:style w:type="paragraph" w:styleId="{key}"{default}>'
            f'<w:name w:val="{name}"/>{base}<w:next w:val="Normal"/><w:qFormat/>'
            f'<w:pPr>{keep}<w:widowControl/>'
            f'<w:spacing w:before="{before}" w:after="120" w:line="264" w:lineRule="auto"/>'
            f'{level}</w:pPr><w:rPr><w:rFonts w:ascii="Segoe UI" w:hAnsi="Segoe UI"/>'
            f'{weight}<w:color w:val="{color}"/><w:sz w:val="{size}"/>'
            '<w:lang w:val="tr-TR"/></w:rPr></w:style>'
        )
    return (f'<w:styles xmlns:w="{_W}">'
            + style("Normal", "Normal", 23, "252630")
            + style("Title", "Title", 44, "181822", heading=-1, bold=True)
            + style("Heading1", "heading 1", 29, "493785", 265, 0, True)
            + style("Heading2", "heading 2", 25, "383650", 160, 1, True)
            + style("MeetingDate", "Tarih ve saat", 21, "55586D", heading=-1)
            + style("Transcript", "Konuşma", 22, "252630")
            + '</w:styles>')


def _numbering():
    levels, nums = [], []
    for n, glyph in enumerate(("•", "☐", "☑"), 1):
        levels.append(
            f'<w:abstractNum w:abstractNumId="{n}"><w:multiLevelType w:val="singleLevel"/>'
            f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
            f'<w:lvlText w:val="{glyph}"/><w:lvlJc w:val="left"/>'
            '<w:pPr><w:tabs><w:tab w:val="num" w:pos="420"/></w:tabs>'
            '<w:ind w:left="420" w:hanging="420"/></w:pPr>'
            '<w:rPr><w:rFonts w:ascii="Segoe UI Symbol" w:hAnsi="Segoe UI Symbol" w:hint="default"/>'
            '<w:color w:val="493785"/></w:rPr></w:lvl></w:abstractNum>')
        nums.append(f'<w:num w:numId="{n}"><w:abstractNumId w:val="{n}"/></w:num>')
    return f'<w:numbering xmlns:w="{_W}">' + "".join(levels + nums) + '</w:numbering>'


def _run(text, prop=""):
    return f'<w:r>{prop}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


@dataclass(frozen=True)
class Paragraph:
    """Shared, plain-text representation. No HTML, images or link resolution."""
    text: str
    style: str = "Normal"
    number: int | None = None
    source: str = ""

    def runs(self):
        if self.source:
            yield self.source + "\u2002", "source"
        parts = [self.text] if self.source else re.split(r"\*\*(.+?)\*\*", self.text)
        for i, part in enumerate(parts):
            if part:
                plain = re.sub(r"\\([\\\[\]<>*_#~!|\x60])", r"\1", part)
                yield plain, "bold" if i % 2 else "plain"


def _paragraph(block):
    props = f'<w:pStyle w:val="{block.style}"/>'
    if block.number is not None:
        props += f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{block.number}"/></w:numPr>'
    formats = {"plain": "", "bold": "<w:rPr><w:b/></w:rPr>",
               "source": '<w:rPr><w:b/><w:color w:val="54418F"/><w:sz w:val="20"/></w:rPr>'}
    runs = "".join(_run(part, formats[kind]) for part, kind in block.runs())
    return f'<w:p><w:pPr>{props}</w:pPr>{runs}</w:p>'


def _frontmatter(lines):
    """Only a closed opening YAML block is metadata. Never load arbitrary YAML."""
    if not lines or lines[0].strip() != "---" or "---" not in lines[1:]:
        return "", lines
    end = lines.index("---", 1)
    fields = {}
    for row in lines[1:end]:
        key, _, val = row.partition(":")
        fields[key.strip()] = val.strip().strip("\"'")
    when = []
    for key, pattern, output in (("tarih", "%Y-%m-%d", "%d.%m.%Y"), ("saat", "%H:%M", "%H:%M")):
        try:
            when.append(datetime.strptime(fields.get(key, ""), pattern).strftime(output))
        except ValueError:
            pass
    return "   ".join(when), lines[end+1:]


def paragraphs(text):
    when, rows = _frontmatter(_INVALID.sub("", text).lstrip("\ufeff").strip().splitlines())
    title, pending, body = "", [], []
    for line in rows:
        line = line.strip()
        if not line or line in ("-", "*", "- [ ]", "- [ ] Görev · Sorumlu · Tarih"):
            continue
        heading = re.fullmatch(r"(#{1,6})\s+(.+)", line)
        if heading:
            level = len(heading[1])
            if level == 1 and not title and not body and not pending:
                title = heading[2]
            else:
                pending = [(n, h) for n, h in pending if n < level]
                pending.append((level, heading[2]))
            continue
        # Skip template headings whose section was never filled in.
        for level, name in pending:
            body.append(Paragraph(name, "Heading1" if level <= 2 else "Heading2"))
        pending.clear()
        speech = _TRANSCRIPT.fullmatch(line)
        task = re.fullmatch(r"[-*]\s+\[([ xX])\]\s+(.+)", line)
        if speech:
            body.append(Paragraph(speech[3], "Transcript",
                                  source=f"{speech[1]}   {speech[2].strip()}"))
        elif task:
            body.append(Paragraph(task[2], number=2 if task[1] == " " else 3))
        elif line.startswith(("- ", "* ")):
            body.append(Paragraph(line[2:], number=1))
        else:
            # Whole-line emphasis, e.g. the generated no-speech message.
            emphasis = re.fullmatch(r"_([^_]+)_", line)
            body.append(Paragraph(emphasis[1] if emphasis else line))
    if not body:
        raise ValueError("Dışa aktarmak için önce not veya döküm ekle.")
    header = [Paragraph(title or "Toplantı", "Title")]
    if when:
        header.append(Paragraph(when, "MeetingDate"))
    return header + body


def _package(text):
    body = "".join(_paragraph(block) for block in paragraphs(text))
    page = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1200" w:right="1300" w:bottom="1200" w:left="1300" '
            'w:header="600" w:footer="600" w:gutter="0"/></w:sectPr>')
    def rels(*items):
        links = "".join(f'<Relationship Id="rId{i}" Type="{_R}/{kind}" Target="{target}"/>'
                        for i, (kind, target) in enumerate(items, 1))
        return f'<Relationships xmlns="{_PKG}relationships">{links}</Relationships>'
    parts = {
        "[Content_Types].xml": (
            f'<Types xmlns="{_PKG}content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/word/document.xml" ContentType="{_MIME}document.main+xml"/>'
            f'<Override PartName="/word/styles.xml" ContentType="{_MIME}styles+xml"/>'
            f'<Override PartName="/word/numbering.xml" ContentType="{_MIME}numbering+xml"/></Types>'),
        "_rels/.rels": rels(("officeDocument", "word/document.xml")),
        "word/document.xml": f'<w:document xmlns:w="{_W}"><w:body>{body}{page}</w:body></w:document>',
        "word/_rels/document.xml.rels": rels(("styles", "styles.xml"), ("numbering", "numbering.xml")),
        "word/styles.xml": _styles(),
        "word/numbering.xml": _numbering(),
    }
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        for name, xml in parts.items():
            archive.writestr(ZipInfo(name), (_XML + xml).encode("utf-8"), compress_type=ZIP_DEFLATED)
    return data.getvalue()


def write_docx(path: Path, text: str) -> Path:
    """Write only to the user-approved destination. Existing files are never replaced."""
    target = Path(path)
    if target.suffix.lower() != ".docx" or ":" in target.name:
        raise ValueError("Word çıktısı için .docx uzantılı bir dosya seç.")
    contents = _package(text)
    with target.open("xb") as out:
        out.write(contents)
    return target
