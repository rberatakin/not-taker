"""Local Turkish meeting notes. Keep source sentences, never infer names or dates."""
from dataclasses import dataclass
from asr_guard import PREFIX
import re


_ROW = re.compile(r"^[-*]\s+\*\*(\d+:\d{2}(?::\d{2})?)\s*[·|]\s*([^*]+)\*\*\s*(.+)$")
_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
_ABBREVIATION = re.compile(r"(?:\b(?:dr|prof|sn|vb|vs|örn|no|av|doç)|\b[A-ZÇĞİÖŞÜ]|\b\d+)\.$",
                           re.IGNORECASE)
_EMPTY = "_Konuşma algılanmadı._"


def _lower(text):
    return text.translate(str.maketrans("İI", "iı")).lower().replace("\u0307", "")


def _sentences(text):
    """Whisper segments may contain several independent statements."""
    start = 0
    for gap in _BOUNDARY.finditer(text):
        if not _ABBREVIATION.search(text, max(start, gap.start() - 16), gap.start()):
            yield text[start:gap.start()]
            start = gap.end()
    if start < len(text):
        yield text[start:]


_DECISION = "Kararlar"
_TASK = "Sonraki adımlar"
_QUESTION = "Sorular"
_PROPOSAL = "Öneriler"
_RISK = "Riskler ve engeller"
_DETAIL = "Görüşülen konular"
_AGENDA = "Gündem"
_CONTEXT = "Öne çıkanlar"
_MANUAL = "Kişisel notlar"
_RECORDING = "Kayıt ve kullanım"
_NO_DECISION = "Açık bir karar ifadesi bulunamadı."

_QUESTION_MARKERS = re.compile(
    r"\b(?:m[ıiuü](?:y[ıiuü][mz]|s[ıiuü]n(?:[ıiuü]z)?|d[ıiuü]r)?|kim|nasıl|neden|"
    r"hangi|nerede|ne zaman|kaç|acaba)\b")
_PROPOSED = re.compile(
    r"\b(?:önerim(?:iz)?|öneriyorum|öneriyoruz|önerdi|teklifim(?:iz)?|teklif ediyorum)\b|"
    r"\b\w+(?:alım|elim|malıyız|meliyiz)$")
_TENTATIVE = re.compile(
    r"\b(?:öneri\w*|öneriyor\w*|önerdi\w*|teklifim(?:iz)?|teklif ed\w*|"
    r"belki|bence|düşünü\w*|olabilir\w*|muhtemelen|sanırım|"
    r"istersen\w*|diyelim|varsay\w*|planlıyor\w*|gerek\w*|eğer|şayet|şartıyla|koşuluyla|"
    r"\w+(?:alım|elim|ebiliriz|abiliriz|malıyız|meliyiz))\b")
# Keep local control chatter in the detailed note, outside decisions and tasks.
_CONTROLS = re.compile(
    r"\b(?:kayd[ıi]\w*|kayıt\w*|mikrofon\w*|uygulama\w*|programı|ekranı|"
    r"pencere\w*|buton\w*|düğme\w*|tuş\w*|sekmeyi|menüyü|dosyayı|klasörü)\b"
    r"(?:\s+\w+){0,3}\s+"
    r"(?:durdur|başlat|bitir|sonlandır|kapat|aç|tıkla|bas|kaydet|kayded|küçült)"
    r"\w*(?:acağım|eceğim|acağız|eceğiz|yorum|yoruz|alım|elim|ayım|eyim|[dt][ıiuü]m)$")
_CAUTION = re.compile(
    r'\b(?:ama|ancak|fakat|henüz|yok\w*|değil\w*|belirsiz\w*|netleşmedi\w*|iptal\w*|'
    r'vazgeç\w*|geri ald\w*|denildi|dedi\w*|söyle\w*|duydum|galiba|sözde|'
    r'\w+(?:rsa|rse|rs[ae]k|m[ıiuü]ş|seydi|saydı|madı\w*|medi\w*|mamış\w*|memiş\w*|'
    r'meyece\w*|mayaca\w*|mıyorum|miyoruz|mıyor\w*|miyor\w*))\b|["“”«»]')
_CONFIRMED = re.compile(
    r"(?:^(?:kesin |nihai )?karar(?:ımız)?\s*[:–-]\s*\S|"
    r"\b(?:karar (?:verdik|verildi|aldık|alındı)|kararı (?:aldık|alındı)|"
    r"kararlaştırdık|kararlaştırıldı|onayladık|onaylandı|mutabık kaldık|"
    r"anlaştık|kesinleştirdik|kabul edildi|kabul ettik|kararımızı (?:koruyoruz|teyit ettik))[.!]?$)")
_COMMITMENT = re.compile(
    r"^(?:aksiyon|görev|yapılacak)\s*[:–-]\s*\S|"
    r"\b(?:üstleniyorum|üstlendim|"
    # Future tense alone is not a commitment. Require a concrete delivery verb.
    r"(?:araştır|sorgula|hazırla|paylaş|gönder|ilet|sun|güncelle|yaz|ara|düzenle|incele|"
    r"tamamla|oluştur|planla|bildir|yükle|ekle|düzelt|aktar|yayınla|yolla|"
    r"topla|derle|gerçekleştir|imzala|doğrula|raporla|karşılaştır|değerlendir|teslim ed|kontrol ed)"
    r"y?(?:acağım|eceğim|acağız|eceğiz)|"
    r"(?:araştır|sorgula|hazırla|paylaş|gönder|ilet|sun|güncelle|yaz|ara|düzenle|incele|"
    r"tamamla|yap|çıkart|çıkar|topla|oluştur|planla|bildir|yükle|ed|ver|al|"
    r"ekle|bitir|düzelt|getir|aktar|yayınla|aç|kapat|hazırlat|yolla|"
    r"imzala|doğrula|derle|kur|dene|belirle|ayarla|netleştir|çöz|bağla|"
    r"gerçekleştir|toparla|yürüt|raporla|dön|karşılaştır|değerlendir|uygula|onayla|çıkar)"
    r"(?:n|ıl|il|ul|ül)?y?(?:acak|ecek)(?:lar|ler)?"
    r")[.!]?$")
_BLOCKED = re.compile(r"\b(?:risk\w*|engel\w*|gecik\w*|sorun\w*|blokaj\w*|eksik\w*|bekliyor\w*)\b")
_AGENDA_MARKERS = re.compile(
    r"\b(?:gündem(?:imiz)?|bugünkü konumuz|toplantı(?:nın|mızın) amacı|hedefimiz|"
    r"konuşuyoruz|konuşacağız|ele alıyoruz|ele alacağız|görüşüyoruz|görüşeceğiz)\b")
_SMALL_TALK = re.compile(
    r"^(?:(?:merhaba|günaydın|selam|teşekkürler|tamam|evet|hayır|peki|iyi günler|"
    r"sesim geliyor mu|beni duyuyor musunuz|görüşürüz)[,.!?\s]*)+$")
_INQUIRY = re.compile(
    r"\b(?:araştır|sorgula|incele|değerlendir)y?(?:acak|ecek|acağım|eceğim|acağız|eceğiz)(?:lar|ler)?$")
_DIRECT = re.compile(
    r"^(?:peki |o halde )?(?:kim|hangi|nasıl|neden|nerede|ne zaman|kaç|acaba)\b|"
    r"\b(?:kim|acaba|m[ıiuü](?:y[ıiuü][mz]|s[ıiuü]n(?:[ıiuü]z)?|d[ıiuü]r)?)\b")


def _classify(text):
    line = _lower(text).rstrip("\\! .")
    if _CONTROLS.search(line):
        return _RECORDING
    # A question embedded in an assigned investigation is not a direct question.
    inquiry = _INQUIRY.search(line) and not _DIRECT.search(line)
    # An indirect question stating a need is neither a question nor a promise.
    if "?" not in line and re.search(r"\b(?:istiyoruz|gerekiyor|gerekmekte)$", line):
        return _DETAIL
    if "?" in line or (_QUESTION_MARKERS.search(line) and not inquiry):
        return _QUESTION
    if not _CAUTION.search(line):
        if _PROPOSED.search(line):
            return _PROPOSAL
        tentative = _TENTATIVE.search(line)
        if not tentative and _CONFIRMED.search(line):
            return _DECISION
        if _AGENDA_MARKERS.search(line):
            return _AGENDA
        if not tentative and re.search(r"\b(?:gerçekleştir|topla)y?(?:acak|acağım|acağız|ecek|eceğim|eceğiz)$",line) and len(line.split())<3:
            return _DETAIL
        if not tentative and _COMMITMENT.search(line):
            return _TASK
    if _BLOCKED.search(line) and not re.search(r"\b(?:yok\w*|değil\w*)\b", line):
        return _RISK
    return _DETAIL


@dataclass(frozen=True)
class _Item:
    text: str
    section: str

    def bullet(self):
        check = "[ ] " if self.section == _TASK else ""
        return f"- {check}{self.text}"


def _seconds(clock):
    result = 0
    for part in clock.split(":"):
        result = 60 * result + int(part)
    return result


def _passages(transcript):
    """Join adjacent open segments only. A warning or channel change breaks continuity."""
    pending, channel, last = "", None, None
    for row in transcript.splitlines():
        match = _ROW.fullmatch(row.strip())
        if not match or match[3].startswith(PREFIX):
            if pending:
                yield pending
            pending = ""
            if not match and row.strip() and row.strip() != _EMPTY:
                yield row.strip()
            continue
        clock, label, text = match.groups()
        now = _seconds(clock)
        text = text.strip()
        if pending:
            tail = _lower(pending).strip()
            continuation = (channel == label and 0 <= now - last <= 8
                            and not re.search(r"[.!?…]$", tail)
                            and not (_COMMITMENT.search(tail) or _CONFIRMED.search(tail))
                            and not _CONTROLS.search(tail)
                            and (text[0].islower() or text[0].isdigit() or pending.endswith(",")))
            if not continuation:
                yield pending
                pending = ""
        pending = (pending + " " + text).strip()
        channel, last = label, now
    if pending:
        yield pending


def _items(transcript, manual):
    for content in _passages(transcript):
        for sentence in _sentences(content):
            yield _Item(sentence, _classify(sentence))
    for row in manual.splitlines():
        text = re.sub(r"^[-*•]\s+", "", row.strip())
        if text:
            yield _Item(text, _MANUAL)


def _brief(items):
    """Take a small, diverse set of excerpts. Omit repetition only in this mode."""
    groups, seen = {}, set()
    for item in items:
        if item.section == _RECORDING or (
                item.section != _MANUAL and _SMALL_TALK.fullmatch(_lower(item.text))):
            continue
        key = _lower(" ".join(item.text.split())).rstrip("!. ")
        if key in seen:
            continue
        seen.add(key)
        kind = item.section
        if kind not in (_AGENDA, _DECISION, _TASK, _MANUAL, _RISK, _QUESTION, _PROPOSAL):
            kind = _CONTEXT
        groups.setdefault(kind, []).append(item)

    chosen, remaining = [], 70
    first = _AGENDA if _AGENDA in groups else _CONTEXT
    for kind in (first, _DECISION, _TASK, _RISK, _TASK, _QUESTION, _MANUAL,
                 _PROPOSAL, _DECISION, _AGENDA, *([_CONTEXT] * 5)):
        bucket = groups.get(kind)
        if not bucket or len(chosen) >= 5 or remaining < 6:
            continue
        if kind == _CONTEXT:
            # Give facts precedence over greetings and back-channel replies.
            bucket.sort(key=lambda x: len(x.text.split()) < 4)
        item = bucket.pop(0)
        words = item.text.split()
        limit = min(remaining, 26)
        if kind in (_DECISION, _TASK):
            # Never remove qualifications or names from a commitment.
            limit = len(words)
        if len(words) > limit:
            # Show an explicit gap and keep the predicate at the end of the quote.
            tail = min(7, limit // 2)
            text = " ".join(words[:limit-tail] + ["…"] + words[-tail:])
            item = _Item(text, kind)
        chosen.append(_Item(item.text, kind))
        remaining -= min(len(words), limit)
    # Brief notes have an excerpt limit. Never imply that the list is exhaustive.
    return chosen


def generate(mode, transcript, manual="", participants=""):
    """Build a Markdown body without I/O. Verbatim keeps the supplied rows intact."""
    if mode not in ("brief", "full", "verbatim"):
        raise ValueError("Bilinmeyen not türü.")
    if mode == "verbatim":
        return "## Tam döküm\n\n" + (transcript if transcript.strip() else _EMPTY)

    short = mode == "brief"
    warnings = sum(1 for row in transcript.splitlines()
                   if (m := _ROW.fullmatch(row.strip())) and m[3].startswith(PREFIX))
    items = list(_items(transcript, manual))
    sections = {}
    selected = _brief(items) if short else items
    for item in selected:
        sections.setdefault(item.section, []).append(item.bullet())

    blocks = []
    if not short and participants.strip():
        blocks.append("## Katılımcılar\n\n" + " ".join(participants.split()))
    if warnings:
        blocks.append(f"## Ses kontrolü gerekli\n\nTam dökümde işaretlenen {warnings} bölümü kontrol et.")
        if not sections:
            return "\n\n".join(blocks)
    if short and items and not sections:
        blocks.append("## Kısa özet\n\nÖne çıkan bir konu bulunamadı. " + _NO_DECISION)
    elif not sections:
        blocks.append(("## Kısa özet" if short else "## Toplantı notu") + "\n\n" + _EMPTY)
    else:
        for title in dict.fromkeys([_AGENDA, _CONTEXT, _DECISION, _TASK, _RISK, _QUESTION, _PROPOSAL,
                                    _MANUAL, *sections]):
            if title in sections:
                blocks.append("## " + title + "\n\n" + "\n".join(sections[title]))
        if short and len(items) > len(selected):
            blocks.append("Bu özet seçilmiş cümlelerden oluşur. Diğer ayrıntılar için ayrıntılı notu aç.")
        if _DECISION not in sections and not any(i.section == _DECISION for i in items):
            blocks.append(_NO_DECISION)
    return "\n\n".join(blocks)
