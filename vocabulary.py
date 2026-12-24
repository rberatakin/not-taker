"""In-memory hints from reviewed corrections. Call only on an explicit save.

Suggestions require confirmation. This is a spelling aid, not a privacy filter.
No text, term, or recording is stored here.
"""
from difflib import SequenceMatcher
import re
from unicodedata import normalize


_ROW = re.compile(r"^-\s+\*\*(\d{2}:[0-5]\d)\s+·\s+(Mikrofon|Sistem)\*\*\s+(.+)$")
_WORD = re.compile(r"[^\W_]+(?:\+\+|#)?(?:['’][^\W\d_]+)?")
_PRIVATE = re.compile(
    r"[@/\\_=\x60\[\]<>]|[.]\w|\d{4}|(?:\d[\s.-]*){6}|"
    r"\b(?:parola|şifre|sifre|gizli|kimlik|telefon|adres|iban|token|password|"
    r"secret|api\s*(?:key|anahtar\w*)|e-?posta|email|bearer|tcno|pin)\b",
    re.IGNORECASE,
)
_PHRASES = ("Visual Studio Code", "VS Code", "Microsoft Teams", "Google Meet",
            "Not Taker", "Google Drive", "Power BI", "Google Sheets", "GitHub Copilot")
# A small allowlist for words indistinguishable in shape from names or prose.
# Other technical spellings (e.g. camelCase, acronyms) are detected below.
_TECH = frozenset((
    "notion obsidian figma python typescript windows zoom whisper blender slack "
    "docker kubernetes cursor claude gemini antigravity process data database "
    "prompt feedback markdown frontend backend workflow roadmap deployment "
    "meeting framework sprint interface design dashboard loopback "
    "arayüz yazılım transkript mikrofon otomasyon veri klasör aygıtları listele word"
).split())


def _key(word):
    # Merge dotted/dotless variants, including uppercase ASCII English labels.
    return normalize("NFC", word).casefold().replace("i\u0307", "i").replace("ı", "i")


_KNOWN_SHAPES = frozenset(_key(w) for w in (*_PHRASES, *_TECH))


def _entries(current):
    return [" ".join(item.split()) for item in re.split(r"[,;\n]", current[:1600]) if item.strip()]


def merge(current: str, additions: list[str]) -> str:
    """Newest approved terms first. Keep whole entries within decoder limits."""
    result = {}
    used = 0
    for raw in [*reversed(additions[-100:]), *_entries(current)]:
        word = normalize("NFC", " ".join(raw.split()))
        if not re.fullmatch(r"[\w .+/#&'’\-]{1,48}", word) or not any(c.isalpha() for c in word):
            continue
        key = _key(word)
        cost = len(word) + (2 if result else 0)
        if key in result or used + cost > 238:
            continue
        result[key] = word
        used += cost
        if len(result) == 20:
            break
    return ", ".join(result.values())


def _rows(text):
    """Reject ambiguous timestamps, including multiple sessions in one note."""
    rows = {}
    seen_heading = False
    in_transcript = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            if not seen_heading:
                rows.clear()
            seen_heading = True
            in_transcript = _key(line) in ("## transkript", "## tam döküm")
        if seen_heading and not in_transcript:
            continue
        match = _ROW.fullmatch(line)
        if match:
            time, source, body = match.groups()
            key = (time, source)
            rows[key] = None if key in rows or len(body) > 512 or _PRIVATE.search(body) else body
    return rows


def _tokens(body):
    words = [re.split(r"['’]", w)[0] for w in _WORD.findall(normalize("NFC", body))]
    # Group product names before diffing, including partially corrected phrases.
    for phrase in _PHRASES:
        count = len(phrase.split())
        for i in range(len(words) - count, -1, -1):
            candidate = " ".join(words[i:i+count])
            if _key(candidate) == _key(phrase):
                words[i:i+count] = [candidate]
    return words


def _technical(word):
    if _key(word) in _KNOWN_SHAPES:
        return True
    if word in ("C++", "C#"):
        return True
    return (word.isalpha() and 2 <= len(word) <= 22 and
            (word.isupper() and len(word) <= 7
             or re.search(r"[a-zçğıöşü][A-ZÇĞİÖŞÜ]", word) is not None))


def suggestions(original: str, edited: str, current: str) -> list[str]:
    """Offer at most five changed technical terms in matching transcript rows."""
    raw = _rows(original)
    known = {_key(item) for item in _entries(current)}
    result = []
    for key, after in _rows(edited).items():
        before = raw.get(key)
        if not before or not after or before == after:
            continue
        old, new = _tokens(before), _tokens(after)
        if max(len(old), len(new)) > 80:
            continue
        for op, i, j, k, end in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
            if op != "replace" or j - i > 4 or end - k != 1:
                continue
            term = new[k]
            folded = _key(term)
            if folded in known or not _technical(term):
                continue
            known.add(folded)
            result.append(term)
            if len(result) == 5:
                return result
    return result
