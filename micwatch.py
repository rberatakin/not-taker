"""Opt-in Windows Core Audio session hints. No streams, names, or audio data.

The ctypes method numbers follow mmdeviceapi.h and audiopolicy.h, including
the three inherited IUnknown slots. A capture session is not proof of a
meeting. The UI must request confirmation separately and never auto-record.
"""
import ctypes as ct
import os
from contextlib import contextmanager
from uuid import UUID


_PTR = ct.c_void_p
_UINT = ct.c_uint32
_INT = ct.c_int32
_CLSCTX_ALL = 23
_CAPTURE = 1
_DEVICE_ACTIVE = 1
_SESSION_ACTIVE = 1


def _guid(value):
    return (ct.c_uint32 * 4).from_buffer_copy(UUID(value).bytes_le)


_ENUM_CLASS = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
_ENUM_IID = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
_MANAGER_IID = _guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")
_CONTROL_IID = _guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")


def _check(hr):
    if hr < 0:
        raise OSError("Core Audio HRESULT 0x%08X" % (hr & 0xFFFFFFFF))


def _method(obj, slot, *args):
    if not obj.value:
        raise OSError("Null Core Audio interface")
    table = ct.cast(obj, ct.POINTER(ct.POINTER(_PTR))).contents
    return ct.WINFUNCTYPE(_INT, _PTR, *args)(table[slot])


@contextmanager
def _ref(ptr):
    try:
        yield ptr
    finally:
        if ptr.value:
            _method(ptr, 2)(ptr)  # IUnknown::Release


def _out(obj, slot, result_type, *args):
    result = result_type()
    # COM calls below take typed scalar/pointer arguments, then one out pointer.
    call = _method(obj, slot, *(type(arg) for arg in args), _PTR)
    _check(call(obj, *args, ct.byref(result)))
    return result


def _session_pids(device):
    with _ref(_out(device, 3, _PTR, ct.cast(_MANAGER_IID, _PTR),
                   _UINT(_CLSCTX_ALL), _PTR())) as manager:  # IMMDevice::Activate
        with _ref(_out(manager, 5, _PTR)) as sessions:  # GetSessionEnumerator
            for i in range(_out(sessions, 3, _INT).value):
                with _ref(_out(sessions, 4, _PTR, _INT(i))) as control:
                    if _out(control, 3, _INT).value != _SESSION_ACTIVE:  # GetState
                        continue
                    iid = ct.cast(_CONTROL_IID, _PTR)
                    with _ref(_out(control, 0, _PTR, iid)) as extended:
                        yield _out(extended, 14, _UINT).value  # GetProcessId


def _snapshot():
    """Read only state and PID on active capture endpoints, including non-defaults."""
    if os.name != "nt":
        raise OSError("Windows gerekli")
    ole = ct.WinDLL("ole32")
    ole.CoInitializeEx.argtypes = [_PTR, _UINT]
    ole.CoInitializeEx.restype = _INT
    ole.CoUninitialize.argtypes = []
    ole.CoUninitialize.restype = None
    ole.CoCreateInstance.argtypes = [_PTR, _PTR, _UINT, _PTR, _PTR]
    ole.CoCreateInstance.restype = _INT
    _check(ole.CoInitializeEx(None, 0))  # COINIT_MULTITHREADED on worker
    try:
        ptr = _PTR()
        _check(ole.CoCreateInstance(_ENUM_CLASS, None, _CLSCTX_ALL, _ENUM_IID,
                                    ct.byref(ptr)))
        with _ref(ptr) as enum:
            with _ref(_out(enum, 3, _PTR, _INT(_CAPTURE), _UINT(_DEVICE_ACTIVE))) as devices:
                count = _out(devices, 3, _UINT).value
                pids = set()
                failures = 0
                for i in range(count):
                    try:
                        with _ref(_out(devices, 4, _PTR, _UINT(i))) as device:
                            pids.update(_session_pids(device))
                    except OSError:
                        # A USB headset may disappear during enumeration.
                        failures += 1
                if count and count == failures:
                    raise OSError("Ses oturumları okunamadı")
                return pids
    finally:
        ole.CoUninitialize()


class Watcher:
    """Poll on a worker every ~2s. State lives only in this object.

    Two positive samples trigger one hint. Absence for two samples re-arms
    the same process. Disabling stops enumeration and consumes the next
    snapshot as a baseline, preventing feedback from our own recording.
    """

    method = "Windows Core Audio"

    def __init__(self, read=None):
        self._read = read if read is not None else _snapshot
        self._previous = set()
        self._seen = set()
        self._baseline = False
        self._closed = False
        self.error = None

    def poll(self, enabled: bool = True) -> bool:
        if self._closed:
            return False
        if not enabled:
            self._baseline = True
            self._seen.clear()
            self._previous.clear()
            self.error = None
            return False
        try:
            current = set(self._read()) - {0, os.getpid()}
        except Exception:
            self.error = "Mikrofon kullanımı sorgulanamadı."
            self._previous.clear()
            return False
        self.error = None
        if self._baseline:
            self._seen.update(current)
            self._baseline = False
        self._seen.intersection_update(current | self._previous)
        fresh = (current & self._previous) - self._seen
        self._seen.update(fresh)
        self._previous = current
        return bool(fresh)

    def close(self):
        self._closed = True
        self._previous.clear()
        self._seen.clear()
        self.error = None
