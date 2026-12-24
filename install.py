"""Windows bootstrap. Invoke with Kur.cmd, not from inside the app."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
OWNER = ENV / ".not-taker-05"
PYTHON = ENV / "Scripts" / "python.exe"
PINS = ROOT / "requirements.txt"
FLAGS = ["-I", "-B", "-X", "utf8"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def local(path):
    require(path.is_absolute() and not path.drive.startswith("\\\\")
            and ".." not in path.parts and ":" not in str(path)[2:],
            "Yerel diskte bir klasör seç.")
    for item in (*path.parents, path):
        require(not item.is_symlink() and not item.is_junction(),
                "Kurulum yolu bağlantı veya yönlendirme içeriyor.")


def check_env():
    require(OWNER.is_file() and OWNER.read_bytes() == b"Not Taker 0.5\n",
            "Bu .venv başka bir kuruluma ait. Kaynak paketini yeni bir klasöre çıkar.")
    for item in (ENV / "pyvenv.cfg", PYTHON, PYTHON.with_name("pythonw.exe")):
        local(item)
        require(item.is_file(), "Python ortamı eksik. Paketi yeni klasöre çıkar.")
    cfg = (ENV / "pyvenv.cfg").read_text(encoding="utf-8").lower().splitlines()
    require("include-system-site-packages = false" in cfg and
            any(line.startswith("version = 3.13.") for line in cfg),
            "Python ortamı uyumsuz. Paketi yeni klasöre çıkar.")


def preflight():
    require(sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 13)
            and sysconfig.get_platform() == "win-amd64"
            and not sysconfig.get_config_var("Py_GIL_DISABLED"),
            "Standart Python 3.13 x64 gerekli. https://www.python.org/downloads/windows/")
    local(ENV)
    if ENV.exists():
        check_env()
    for name in ("requirements.txt", "app.py", "Baslat.cmd", "model-manifest.json",
                 "notes.py", "setup_models.py", "setup_small.py"):
        local(ROOT / name)
        require((ROOT / name).is_file(), "Paketi tamamen çıkar. Eksik dosya " + name)
    rows = [s.strip() for s in PINS.read_text("utf-8").splitlines()
            if s.strip() and not s.lstrip().startswith("#")]
    require(rows and all(re.fullmatch(r"[\w.-]+==[\w.]+ --hash=sha256:[a-f0-9]{64}", s)
                         for s in rows), "Paket listesi beklenen biçimde değil.")
    if value := os.environ.get("NOTETAKER_INSTALL_REPORT"):
        report = Path(value)
        local(report)
        require(report.parent.is_dir() and report.suffix.lower() == ".json"
                and not report.exists() and not report.is_relative_to(ROOT),
                "Kurulum raporu için proje dışında kullanılmayan bir JSON yolu seç.")
        return report
    return None


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--yes", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = preflight()
    print("Not Taker 0.5 beta | Windows x64 | Python", sys.version.split()[0], flush=True)
    if args.check:
        print("Ön kontrol geçti. Dosya indirilmedi ve kurulum yapılmadı.")
        return 0

    print("Bu klasörde ayrı bir Python ortamı hazırlanacak (.venv).")
    print("PyPI paketleri ve Hugging Face üzerinden Base modeli (yaklaşık 148 MB) indirilecek.")
    print("Model kullanıcı hesabının yerel uygulama verileri altında tutulacak.")
    print("Kayıt başlamaz. Yönetici izni, Git veya Visual Studio gerekmez.", flush=True)
    if not args.yes and input("Kurulsun mu? [E/h] ").strip().lower() not in {"e", "evet"}:
        print("Kurulum iptal edildi.")
        return 1

    env = {k:v for k,v in os.environ.items() if not k.upper().startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull

    def run(command, **kwargs):
        return subprocess.run(command, check=True, cwd=ROOT, env=env, **kwargs)

    if not ENV.exists():
        print("Yerel ortam oluşturuluyor…", flush=True)
        run([sys.executable, *FLAGS, "-m", "venv", ENV])
        with OWNER.open("xb") as f:
            f.write(b"Not Taker 0.5\n")
    check_env()
    pip = [PYTHON, *FLAGS, "-m", "pip", "--isolated", "--disable-pip-version-check"]
    cmd = [*pip, "install", "--no-input", "--index-url", "https://pypi.org/simple",
           "--only-binary=:all:", "--require-hashes", "-r", PINS]
    print("Paketler kuruluyor…", flush=True)
    if report:
        result = run([*cmd, "--quiet", "--report", "-"], stdout=subprocess.PIPE)
        with report.open("xb") as stream:
            stream.write(result.stdout)
    else:
        run(cmd)
    run([*pip, "check"])
    print("Base modeli hazırlanıyor…", flush=True)
    run([PYTHON, "-s", "-B", "-X", "utf8", "setup_models.py", "base"])
    print("Kurulum tamamlandı. Uygulamayı açmak için Baslat.cmd dosyasına çift tıkla.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as exc:
        sys.exit(str(exc))
    except (EOFError, KeyboardInterrupt):
        sys.exit("Kurulum iptal edildi.")
    except (subprocess.CalledProcessError, OSError):
        sys.exit("Kurulum tamamlanmadı. Bağlantıyı, boş alanı ve klasör izinlerini kontrol et.")
