"""Not Taker • offline transcription, storage, and plain Markdown."""
import os
for _k, _v in {"HF_HUB_OFFLINE":"1", "HF_HUB_DISABLE_TELEMETRY":"1",
               "HF_HUB_DISABLE_IMPLICIT_TOKEN":"1", "OMP_NUM_THREADS":"2",
               "OPENBLAS_NUM_THREADS":"1"}.items():
    os.environ[_k] = _v

from asr_guard import checked_rows
import hashlib
import io
import json
from datetime import datetime
from pathlib import Path
import re
import wave

ROOT = Path(__file__).resolve().parent
STATE = Path(os.environ["LOCALAPPDATA"]) / "NotTakerBeta05"
MODEL = STATE / "models" / "base"
LOCAL = STATE / "data"
RAW = STATE / "audio"
SUGGESTED = Path.home() / "Documents"
TRACKS = ("Mikrofon", "Sistem")


def verify_model(folder=MODEL):
    if not (folder / "model.bin").is_file():
        raise FileNotFoundError("Base modeli kurulu değil. Kurulum yönergesinde setup_models.py base adımına bak.")
    specs = json.loads((ROOT / "model-manifest.json").read_text("utf-8"))
    for name, expected in specs["files"].items():
        with (folder / name).open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest().upper() != expected.upper():
                raise ValueError("Model dosyası bozuk: " + name)


def load_model():
    verify_model()
    from faster_whisper import WhisperModel
    return WhisperModel(str(MODEL), device="cpu", cpu_threads=2, num_workers=1,
                        compute_type="int8", local_files_only=True)


def stamp(seconds):
    minutes, secs = divmod(max(0, int(seconds)), 60)
    return f"{minutes:02d}:{secs:02d}"


def header(title, started):
    template = (ROOT / "Toplanti-Sablonu.md").read_text("utf-8")
    return (template.replace("{{date}}", started.strftime("%Y-%m-%d"))
            .replace("{{time}}", started.strftime("%H:%M"))
            .replace("{{title}}", " ".join(title.split()) or "Toplantı").rstrip() + "\n\n")


def render(lines):
    rows = []
    for t, label, words in sorted(lines, key=lambda r: r[0]):
        words = " ".join(words.split())
        if words:
            # Keep ASR text literal, including Markdown-like commands.
            words = re.sub(r"([\\\[\]<>*_#~!|\x60])", r"\\\1", words)
            rows.append(f"- **{stamp(t)} · {label}** {words}")
    return "\n".join(rows) or "_Konuşma algılanmadı._"


def checked_folder(folder, root=Path.home()):
    folder = Path(folder).resolve(strict=True)
    if not folder.is_dir() or folder == folder.parent:
        raise ValueError("Bir alt klasör seç.")
    if root is not None:
        root = Path(root).resolve(strict=True)
        if not folder.is_relative_to(root) or folder == root:
            raise ValueError("Tanımlanan kişisel alanın altında bir klasör seç.")
    parts = folder.relative_to(root).parts if root else folder.parts
    if any(re.search(r"şirket|^onedrive|^\.obsidian|^iş ve projeler", p.lower().replace("\u0307",""))
           for p in parts):
        raise ValueError("Bu konuma aktarılamaz. Kişisel bir klasör seç.")
    return folder


def save(folder, text, now=None, root=Path.home()):
    folder = checked_folder(folder, root)
    if not text.strip():
        raise ValueError("Boş not kaydedilemez.")
    filename = (now or datetime.now()).strftime("%Y-%m-%d %H-%M-%S - Toplantı.md")
    target = folder / filename
    with target.open("x", encoding="utf-8", newline="\n") as dest:
        dest.write(text.rstrip() + "\n")
    return target


def decode(model, path, label, language, progress):
    """Bound RAM by processing each mono PCM track in two-minute windows."""
    from faster_whisper.audio import decode_audio
    rows = []
    with wave.open(str(path), "rb") as src:
        rate = src.getframerate()
        assert src.getsampwidth() == 2 and src.getnchannels() == 1
        while src.tell() < src.getnframes():
            offset = src.tell() / rate
            pcm = src.readframes(rate * 120)
            if not pcm:
                raise IOError("Ses dosyası eksik.")
            progress(f"{label}  ·  {stamp(offset)} / {stamp(src.getnframes()/rate)}")
            if not pcm.strip(b"\x00"):
                continue
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(rate)
                wav.writeframes(pcm)
            buf.seek(0)
            samples = decode_audio(buf, sampling_rate=16000)
            segments, _ = model.transcribe(samples, language=language, vad_filter=True,
                                           beam_size=1, condition_on_previous_text=False)
            def retry_notice(start):
                progress(f"{label} · {stamp(offset+start)} · Tekrar şüphesi, sözlüksüz kontrol ediliyor")
            backend = getattr(model, "retry_backend", model)
            checked = checked_rows(segments, samples, language, backend, retry_notice)
            rows.extend((offset + start, label, text) for start, text in checked)
    return rows


def transcribe(paths, language="tr", progress=lambda _: None):
    progress("Model doğrulanıyor")
    model = load_model()
    lines = []
    for path, name in zip(paths, TRACKS, strict=True):
        lines.extend(decode(model, path, name, language, progress))
    return sorted(lines, key=lambda r: r[0])


def remove_session(folder):
    # Never recursively delete or follow a redirected directory.
    if folder.is_symlink() or folder.is_junction():
        raise OSError("Oturum dizini yönlendirilmiş.")
    for name in ("mic.wav", "system.wav"):
        (folder / name).unlink(missing_ok=True)
    folder.rmdir()
