"""Only resolve the current profile's own recording IDs and user-selected folders."""
from pathlib import Path
import re
import stat
import notes

SESSION=re.compile(r"\d{8}-\d{6}-[0-9a-f]{12}")
CHANNELS={"Mikrofon":"mic.wav","Sistem":"system.wav"}


def local(path, directory):
    try:
        meta=path.lstat()
    except (OSError,ValueError):
        return False
    if stat.S_ISLNK(meta.st_mode) or getattr(meta,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return False
    return stat.S_ISDIR(meta.st_mode) if directory else (
        stat.S_ISREG(meta.st_mode) and meta.st_nlink==1 and meta.st_size>44)


def session_path(session):
    if not isinstance(session,str) or not SESSION.fullmatch(session):
        return None
    path=notes.RAW/session
    if not all(local(folder,True) for folder in (notes.STATE,notes.RAW,path)):
        return None
    return path


def session_key(retained):
    if not retained:
        return ""
    path=Path(retained)
    if path.parent!=notes.RAW or path!=session_path(path.name):
        return ""
    return path.name


def tracks(session):
    path=session_path(session)
    if path is None:
        return {}
    return {source:path/name for source,name in CHANNELS.items() if local(path/name,False)}


def output_folder(value):
    directory=Path(value)
    if not directory.is_absolute() or directory.drive.startswith("\\\\") or ".." in directory.parts:
        raise ValueError("Bu bilgisayarda kişisel bir klasör seç.")
    if not directory.is_relative_to(Path.home()):
        raise ValueError("Windows kullanıcı klasörünün altında bir konum seç.")
    directory=notes.checked_folder(directory,Path.home())
    if directory.is_relative_to(notes.STATE.resolve()) or directory.is_relative_to(notes.ROOT.resolve()):
        raise ValueError("Proje ve uygulama verileri dışında kişisel bir klasör seç.")
    return directory


def previous_folder(value):
    if value and isinstance(value,str):
        try:
            return output_folder(value)
        except (ValueError,RuntimeError,OSError):
            pass
    return None
