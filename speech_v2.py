"""Offline Turkish transcription with optional spelling hints for English terms.

Use an explicit glossary only for the terms relevant to this meeting.
The decoder can still miss a name or invent a hinted word. Keep the unedited
model output available separately when applying corrections.
"""
import re
import notes  # Applies process-local offline and CPU settings before model import.
from setup_small import FILES, SMALL, check

DEFAULT_GLOSSARY = (
    "Not Taker, Notion, VS Code, Visual Studio Code, GitHub, ChatGPT, "
    "Google Meet, Microsoft Teams, Zoom, API, data, process, prompt"
)


def small_installed():
    """Fast availability check for the UI. verify_model checks the actual hashes."""
    try:
        return all((SMALL / name).stat().st_size == size for name, (size, _) in FILES.items())
    except OSError:
        return False


def verify_model(quality=True):
    if not quality:
        notes.verify_model()
        return
    if not small_installed():
        raise FileNotFoundError("Small eksik. setup_models.py small komutunu çalıştır veya Base seç.")
    for name, (size, digest) in FILES.items():
        check(SMALL / name, size, digest)


def _terms(glossary):
    """Bound context and retain distinct spellings without parsing instructions."""
    result = {}
    for entry in re.split(r"[,;\n]", (glossary or "")[:1600]):
        word = " ".join(entry.split())
        if not re.fullmatch(r"[\w .+/#&'’\-]{1,48}", word):
            continue
        if len(result) >= 20 or len(", ".join(result.values())) + len(word) > 238:
            break
        result.setdefault(word.casefold(), word)
    return result


# Only very specific spelling variants. Do not translate ordinary Turkish words.
_ALIASES = {
    "VS Code": r"v[ ]?s[ ]?code|v[jş][ ]studio[ ]code",
    "Visual Studio Code": r"visual[ ]studio[ ]code",
    "GitHub": r"git[ ]?hub",
    "ChatGPT": r"chat[ ]?g[ ]?p[ ]?t",
    "Notion": r"notion",
    "Not Taker": r"not[ ]?taker|not[ ]tak[ıi]r",
    "Google Meet": r"google[ ]meet",
    "Microsoft Teams": r"microsoft[ ]teams",
}


def correct_terms(text, glossary):
    """Return a new string for optional review. Avoid links, code and identifiers."""
    terms = _terms(glossary)
    enabled = [(word, expr) for word, expr in _ALIASES.items() if word.casefold() in terms]
    if not enabled:
        return text
    union = "|".join(f"(?P<a{i}>{expr})" for i, (_, expr) in enumerate(enabled))
    exclude = r"(?:https?://|www\.)\S+|\x60[^\x60\n]*\x60|\[\[.*?\]\]|\[[^\n]*?\]\([^)\n]*\)"
    mask = re.compile(rf"(?P<skip>{exclude})|(?<![\w/@\\-])(?:{union})(?![\w/@\\-]|\.\w)", re.I)
    return mask.sub(lambda m: m[0] if m.lastgroup == "skip" else enabled[int(m.lastgroup[1:])][0], text)


class _Decoder:
    """Reuse notes.decode's bounded PCM windows and per-source timestamps."""
    def __init__(self, model, quality, glossary):
        self.model = model
        self.quality = quality
        self.hints = ", ".join(_terms(glossary).values()) or None

    def transcribe(self, samples, **options):
        # Hotwords are applied on every decoding window. Initial prompts alone
        # are discarded after the first when previous text conditioning is off.
        options.update(task="transcribe", beam_size=4 if self.quality else 1,
                       temperature=0.0, condition_on_previous_text=False,
                       vad_filter=True, hotwords=self.hints)
        if options.get("language") == "auto":
            options.update(language=None, multilingual=True)
        return self.model.transcribe(samples, **options)


def transcribe(paths, language="tr", progress=lambda _: None, *, quality=True, glossary=""):
    """Return raw (seconds, source, text) tuples. No replacement or translation."""
    progress("Small doğrulanıyor" if quality else "Base doğrulanıyor")
    verify_model(quality)
    from faster_whisper import WhisperModel
    model = WhisperModel(str(SMALL if quality else notes.MODEL), device="cpu",
                         cpu_threads=4, num_workers=1, compute_type="int8",
                         local_files_only=True)
    decoder = _Decoder(model, quality, glossary)
    lines = []
    for path, source in zip(paths, notes.TRACKS, strict=True):
        lines.extend(notes.decode(decoder, path, source, language, progress))
    return sorted(lines, key=lambda row: row[0])
