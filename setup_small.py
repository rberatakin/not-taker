"""Manual installer for the optional multilingual SYSTRAN small model (MIT).

Only public model files for a pinned revision are requested. Existing files
are verified and never replaced. This module performs no I/O on import.
"""
import hashlib
from notes import STATE

SMALL = STATE / "models" / "small"
REVISION = "536b0662742c02347bc0e980a01041f333bce120"
URL = f"https://huggingface.co/Systran/faster-whisper-small/resolve/{REVISION}/"
FILES = {
    "config.json": (2370, "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828"),
    "tokenizer.json": (2203239, "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab"),
    "vocabulary.txt": (459861, "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913"),
    "model.bin": (483546902, "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671"),
}


def check(path, size, digest):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
        raise ValueError(f"Model • Boyut uyuşmuyor: {path.name}")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError(f"Model • SHA-256 uyuşmuyor: {path.name}")


if __name__ == "__main__":
    from setup_models import install
    install("small")
