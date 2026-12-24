"""Explicit, integrity-checked download of Base, Small or Turbo. Windows only."""
import argparse
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.error import URLError
import notes
import setup_small

BASE_SIZES = {"config.json":2309, "tokenizer.json":2203239,
              "vocabulary.txt":459861, "model.bin":145217532}


TURBO = notes.STATE / "models" / "turbo"
TURBO_URL = ("https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/"
             "resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/")
TURBO_FILES = {
    "config.json": (2263, "b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e"),
    "tokenizer.json": (2710337, "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd"),
    "preprocessor_config.json": (340, "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711"),
    "vocabulary.json": (1068114, "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1"),
    "model.bin": (1617884929, "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da"),
}


class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https":
            raise ValueError("Yalnızca HTTPS yönlendirmesine izin verilir.")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def spec(which):
    if which=="turbo":
        return TURBO, TURBO_URL, TURBO_FILES
    if which=="small":
        return setup_small.SMALL, setup_small.URL, setup_small.FILES
    if which!="base":
        raise ValueError("Geçersiz model")
    manifest=json.loads((notes.ROOT/"model-manifest.json").read_text("utf-8"))
    revision=manifest["revision"]
    if not re.fullmatch(r"[a-f0-9]{40}",revision):
        raise ValueError("Model sürümü doğrulanamadı.")
    files={name:(size,manifest["files"][name].lower()) for name,size in BASE_SIZES.items()}
    return notes.MODEL, f"https://huggingface.co/Systran/faster-whisper-base/resolve/{revision}/", files


def download(url, path, size, digest):
    tmp=None
    try:
        opener=build_opener(SecureRedirect)
        with opener.open(url,timeout=180) as remote:
            if urlsplit(remote.url).scheme!="https":
                raise ValueError("Güvenli bağlantı gerekli.")
            with NamedTemporaryFile(dir=path.parent,delete=False) as out:
                tmp=Path(out.name)
                remaining=size
                while data:=remote.read(1024*1024):
                    remaining-=len(data)
                    if remaining<0:
                        raise ValueError("Beklenenden büyük dosya.")
                    out.write(data)
        setup_small.check(tmp,size,digest)
        if path.exists() or path.is_symlink():
            raise FileExistsError(path.name)
        # Windows rename refuses to replace an existing file.
        tmp.rename(path)
        tmp=None
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def install(which, verify_only=False):
    directory, url, files=spec(which)
    for folder in [notes.STATE, notes.STATE/"models", directory]:
        if folder.is_symlink() or folder.is_junction():
            raise ValueError("Yönlendirilmiş model klasörü kullanılamaz.")
        if not verify_only:
            folder.mkdir(exist_ok=True)
    for name,(size,digest) in files.items():
        target=directory/name
        if not target.exists():
            if verify_only:
                raise FileNotFoundError(name)
            print("İndiriliyor",which,name,size,flush=True)
            download(url+name,target,size,digest)
        setup_small.check(target,size,digest)
        print("SHA-256 OK",which,name,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model",choices=("base","small","turbo"))
    parser.add_argument("--verify-only",action="store_true",help="Ağ bağlantısı kurmadan doğrula")
    args=parser.parse_args()
    try:
        install(args.model,args.verify_only)
    except (URLError,OSError,ValueError) as exc:
        raise SystemExit(f"Model kurulumu tamamlanmadı ({type(exc).__name__}). "
                         "Disk alanını, bağlantıyı ve mevcut dosyaları kontrol et. "
                         "Daha önce yazılan dosyaların üzerine yazılmadı.") from None
