"""Local, paginated A4 output from the same paragraphs as the Word export."""
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QFont, QGuiApplication, QPageSize, QPainter, QPdfWriter,
    QTextCharFormat, QTextLayout, QTextOption,
)

from word_export import paragraphs


# At 144 dpi, two drawing units equal one typographic point.
_LEFT, _TOP = 120, 146
_INK, _ACCENT, _GREY = "#242534", "#503B91", "#606578"
_STYLES = {
    # pixel size, colour, space before, space after
    "Title": (45, "#191A26", 0, 16),
    "Heading1": (29, _ACCENT, 24, 12),
    "Heading2": (25, "#383650", 18, 10),
    "Normal": (23, _INK, 0, 13),
    "Transcript": (22, _INK, 0, 14),
}


def _font(size, bold=False):
    font = QFont("Segoe UI")
    font.setPixelSize(size)
    font.setBold(bold)
    return font


def _layout(block, width, size, writer):
    """Keep the transcript literal. Qt text ranges count UTF-16 code units."""
    parts, formats, start = [], [], 0
    for part, kind in block.runs():
        length = len(part.encode("utf-16-le")) // 2
        if kind != "plain":
            fmt = QTextCharFormat()
            fmt.setFontWeight(QFont.Weight.Bold)
            if kind == "source":
                fmt.setForeground(QColor(_ACCENT))
            span = QTextLayout.FormatRange()
            span.start, span.length, span.format = start, length, fmt
            formats.append(span)
        parts.append(part)
        start += length
    layout = QTextLayout("".join(parts), _font(size, block.style in ("Title", "Heading1", "Heading2")), writer)
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(option)
    layout.setFormats(formats)
    layout.beginLayout()
    while (line := layout.createLine()).isValid():
        line.setLineWidth(width)
    layout.endLayout()
    return layout


def _frame(painter, width, height, date, page):
    painter.save()
    painter.setPen(QColor(_ACCENT))
    painter.setFont(_font(18, True))
    painter.drawText(_LEFT, 89, "NOT TAKER")
    painter.setFont(_font(19))
    painter.setPen(QColor(_GREY))
    align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
    painter.drawText(QRectF(_LEFT, 58, width, 45), align, date)
    painter.fillRect(_LEFT, 113, width, 2, QColor("#DEDFE7"))
    painter.fillRect(_LEFT, 112, 98, 4, QColor(_ACCENT))
    painter.fillRect(_LEFT, height - 101, width, 2, QColor("#DEDFE7"))
    painter.drawText(QRectF(_LEFT, height - 90, width, 45), align, f"Sayfa {page}")
    painter.restore()


def _marker(painter, number, y):
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(_ACCENT))
    if number == 1:
        painter.drawEllipse(QRectF(_LEFT + 5, y + 12, 9, 9))
    else:
        painter.drawRoundedRect(QRectF(_LEFT, y + 7, 20, 20), 4, 4)
        if number == 2:
            painter.setBrush(QColor("white"))
            painter.drawRoundedRect(QRectF(_LEFT + 2, y + 9, 16, 16), 2, 2)
        else:
            pen = painter.pen()
            pen.setStyle(Qt.PenStyle.SolidLine)
            pen.setColor(QColor("white"))
            pen.setWidthF(2.4)
            painter.setPen(pen)
            painter.drawLine(_LEFT + 4, y + 17, _LEFT + 8, y + 21)
            painter.drawLine(_LEFT + 8, y + 21, _LEFT + 16, y + 13)
    painter.restore()


def _render(writer, painter, blocks):
    width = writer.width() - 2 * _LEFT
    height = writer.height()
    bottom = height - 130
    date = next((b.text for b in blocks if b.style == "MeetingDate"), "")
    page, y = 1, _TOP
    _frame(painter, width, height, date, page)
    for block in blocks:
        if block.style == "MeetingDate":
            continue
        size, colour, before, after = _STYLES[block.style]
        indent = 36 if block.number else 0
        layout = _layout(block, width - indent, size, writer)
        count = layout.lineCount()
        if y > _TOP:
            y += before
        painter.setPen(QColor(colour))
        for i in range(count):
            line = layout.lineAt(i)
            step = line.height() + 4
            # Keep headings with following text. Avoid isolated first/last lines.
            reserve = 0
            if block.style in ("Title", "Heading1", "Heading2"):
                reserve = after + 90 + min(count - i - 1, 2) * step
            elif (i == 0 and count > 1) or i == count - 2:
                reserve = step
            if y + step + reserve > bottom and y > _TOP:
                if not writer.newPage():
                    raise OSError("Yeni PDF sayfası açılamadı.")
                page += 1
                y = _TOP
                _frame(painter, width, height, date, page)
            if block.number and i == 0:
                _marker(painter, block.number, y)
            line.draw(painter, QPointF(_LEFT + indent, y))
            y += step
        y += after


def write_pdf(path: Path, text: str) -> Path:
    """Render to memory first. Never truncate an existing file or fetch resources."""
    target = Path(path)
    if target.suffix.lower() != ".pdf" or ":" in target.name:
        raise ValueError("PDF çıktısı için .pdf uzantılı bir dosya seç.")
    blocks = paragraphs(text)
    if not isinstance(QGuiApplication.instance(), QGuiApplication):
        raise RuntimeError("PDF için Not Taker uygulamasını aç.")
    buf = QBuffer()
    if not buf.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError("PDF belleği açılamadı.")
    writer = QPdfWriter(buf)
    writer.setCreator("Not Taker")
    writer.setTitle(blocks[0].text)
    writer.setResolution(144)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageMargins(QMarginsF(0, 0, 0, 0))
    painter = QPainter(writer)
    if not painter.isActive():
        raise OSError("PDF oluşturulamadı.")
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        _render(writer, painter, blocks)
    finally:
        painter.end()
    data = bytes(buf.data())
    buf.close()
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise OSError("PDF tamamlanamadı.")
    with target.open("xb") as out:
        out.write(data)
    return target
