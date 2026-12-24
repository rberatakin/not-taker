"""Local Turkish meeting notes. Keep source sentences, never infer names or dates."""
from dataclasses import dataclass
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
    r"anlaştık|kesinleştirdik|kabul edildi|kabul ettik)[.!]?$)")
_COMMITMENT = re.compile(
    r"^(?:aksiyon|görev|yapılacak)\s*[:–-]\s*\S|"
    r"\b(?:üstleniyorum|üstlendim|"
    # Future tense alone is not a commitment. Require a concrete delivery verb.
    r"(?:hazırla|paylaş|gönder|ilet|sun|güncelle|yaz|ara|düzenle|incele|"
    r"tamamla|oluştur|planla|bildir|yükle|ekle|düzelt|aktar|yayınla|yolla|"
    r"imzala|doğrula|raporla|karşılaştır|değerlendir|teslim ed|kontrol ed)"
    r"y?(?:acağım|eceğim|acağız|eceğiz)|"
    r"(?:hazırla|paylaş|gönder|ilet|sun|güncelle|yaz|ara|düzenle|incele|"
    r"tamamla|yap|çıkart|çıkar|topla|oluştur|planla|bildir|yükle|ed|ver|al|"
    r"ekle|bitir|düzelt|getir|aktar|yayınla|aç|kapat|hazırlat|yolla|"
    r"imzala|doğrula|derle|kur|dene|belirle|ayarla|netleştir|çöz|bağla|"
    r"toparla|yürüt|raporla|dön|karşılaştır|değerlendir|uygula|onayla|çıkar)"
    r"(?:n|ıl|il|ul|ül)?y?(?:acak|ecek)(?:lar|ler)?"
    r")[.!]?$")
_BLOCKED = re.compile(r"\b(?:risk\w*|engel\w*|gecik\w*|sorun\w*|blokaj\w*|eksik\w*|bekliyor\w*)\b")
_AGENDA_MARKERS = re.compile(
    r"\b(?:gündem(?:imiz)?|bugünkü konumuz|toplantının amacı|hedefimiz|"
    r"konuşuyoruz|konuşacağız|ele alıyoruz|ele alacağız|görüşüyoruz|görüşeceğiz)\b")
_SMALL_TALK = re.compile(
    r"^(?:(?:merhaba|günaydın|selam|teşekkürler|tamam|evet|hayır|peki|iyi günler|"
    r"sesim geliyor mu|beni duyuyor musunuz|görüşürüz)[,.!?\s]*)+$")
_TOPICS = (
    ("Bütçe ve maliyet", r"\b(?:bütçe|maliyet|fiyat|ödeme|fatura|gelir|harcama|lira|tl\b)"),
    ("Takvim ve teslim", r"\b(?:takvim|teslim|tarih|hafta|süre|vade|lansman|yayın|toplantı)"),
    ("Ürün ve tasarım", r"\b(?:ürün|tasarım|ekran|arayüz|prototip|renk|kullanıcı)"),
    ("Teknik konular", r"\b(?:test|sunucu|hata|yazılım|altyapı|veri|sürüm|entegrasyon|api\b)"),
    ("Müşteri ve satış", r"\b(?:müşteri|satış|pazar|kampanya|reklam|sipariş)"),
)


def _classify(text):
    line = _lower(text).rstrip("\\! .")
    if _CONTROLS.search(line):
        return _RECORDING
    if "?" in line or _QUESTION_MARKERS.search(line):
        return _QUESTION
    if not _CAUTION.search(line):
        if _PROPOSED.search(line):
            return _PROPOSAL
        tentative = _TENTATIVE.search(line)
        if not tentative and _CONFIRMED.search(line):
            return _DECISION
        if _AGENDA_MARKERS.search(line):
            return _AGENDA
        if not tentative and _COMMITMENT.search(line):
            return _TASK
    if _BLOCKED.search(line) and not re.search(r"\b(?:yok\w*|değil\w*)\b", line):
        return _RISK
    return next((title for title, marker in _TOPICS if re.search(marker, line)), _DETAIL)


@dataclass(frozen=True)
class _Item:
    text: str
    source: str
    section: str

    def bullet(self, short=False):
        check = "[ ] " if self.section == _TASK else ""
        source = self.source.split(" · ")[0] if short else self.source
        prefix = f"**{source}** " if source else ""
        return f"- {check}{prefix}{self.text}"


def _items(transcript, manual):
    for row in transcript.splitlines():
        row = row.strip()
        if not row or row == _EMPTY:
            continue
        match = _ROW.fullmatch(row)
        source = f"{match[1]} · {match[2].strip()}" if match else ""
        content = match[3] if match else row
        for sentence in _sentences(content):
            yield _Item(sentence, source, _classify(sentence))
    for row in manual.splitlines():
        text = re.sub(r"^[-*•]\s+", "", row.strip())
        if text:
            yield _Item(text, "", _MANUAL)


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
    for kind in (first, _DECISION, _TASK, _RISK, _QUESTION, _MANUAL,
                 _PROPOSAL, _TASK, _DECISION, _CONTEXT, _AGENDA):
        bucket = groups.get(kind)
        if not bucket or len(chosen) >= 5 or remaining < 6:
            continue
        if kind == _CONTEXT:
            # Give facts precedence over greetings and back-channel replies.
            bucket.sort(key=lambda x: (x.section == _DETAIL, len(x.text.split()) < 4))
        item = bucket.pop(0)
        words = item.text.split()
        limit = min(remaining, 26)
        if len(words) > limit:
            # Show an explicit gap and keep the predicate at the end of the quote.
            tail = min(7, limit // 2)
            text = " ".join(words[:limit-tail] + ["…"] + words[-tail:])
            item = _Item(text, item.source, kind)
        chosen.append(_Item(item.text, item.source, kind))
        remaining -= min(len(words), limit)
    return chosen


def generate(mode, transcript, manual="", participants=""):
    """Build a Markdown body without I/O. Verbatim keeps the supplied rows intact."""
    if mode not in ("brief", "full", "verbatim"):
        raise ValueError("Bilinmeyen not türü.")
    if mode == "verbatim":
        return "## Tam döküm\n\n" + (transcript if transcript.strip() else _EMPTY)

    short = mode == "brief"
    items = list(_items(transcript, manual))
    sections = {}
    for item in _brief(items) if short else items:
        sections.setdefault(item.section, []).append(item.bullet(short))

    blocks = []
    if not short and participants.strip():
        blocks.append("## Katılımcılar\n\n" + " ".join(participants.split()))
    if short and items and not sections:
        blocks.append("## Kısa özet\n\nÖne çıkan bir konu bulunamadı. " + _NO_DECISION)
    elif not sections:
        blocks.append(("## Kısa özet" if short else "## Toplantı notu") + "\n\n" + _EMPTY)
    else:
        sections.setdefault(_DECISION, [_NO_DECISION])
        for title in dict.fromkeys([_AGENDA, _CONTEXT, _DECISION, _TASK, _RISK, _QUESTION, _PROPOSAL,
                                    _MANUAL, *sections]):
            if title in sections:
                blocks.append("## " + title + "\n\n" + "\n".join(sections[title]))
    return "\n\n".join(blocks)
