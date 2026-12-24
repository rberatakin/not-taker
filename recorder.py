"""Two WASAPI inputs. No device access during import or GUI startup."""
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from queue import Queue, Empty, Full
import shutil
from threading import Event
from time import monotonic
import uuid
import wave

import notes

MAX_SECONDS = 3600
RESERVE = 300 * 1024**2


def discover():
    import pyaudiowpatch as pa
    with pa.PyAudio() as host:
        api = host.get_host_api_info_by_type(pa.paWASAPI)["index"]
        inputs = [d for d in host.get_device_info_generator()
                  if d["hostApi"] == api and d["maxInputChannels"] > 0]
        return tuple([d for d in inputs if bool(d["isLoopbackDevice"]) == loop]
                     for loop in (False, True))


def fingerprint(d):
    return tuple(d[k] for k in ("index", "hostApi", "name", "maxInputChannels",
                                "defaultSampleRate", "isLoopbackDevice"))


class Streams:
    def __init__(self, host, pa, devices, stop):
        self.host, self.pa, self.devices, self.stop = host, pa, devices, stop
        self.queue = Queue(maxsize=384)
        self.fault = None
        self.channels = [int(d["maxInputChannels"]) for d in devices]
        self.rates = [int(d["defaultSampleRate"]) for d in devices]
        self.written = [0, 0]
        self.peaks = [0, 0]

    def callback(self, track):
        def receive(data, frames, timing, flags):
            if self.stop.is_set():
                return None, self.pa.paComplete
            if flags or not data:
                self.fault = f"{notes.TRACKS[track]} tampon hatası ({flags})"
                self.stop.set()
                return None, self.pa.paAbort
            try:
                self.queue.put_nowait((track, data, monotonic(), frames))
            except Full:
                self.fault = "Ses kuyruğu doldu. Kayıt sonlandırıldı."
                self.stop.set()
                return None, self.pa.paAbort
            return None, self.pa.paContinue
        return receive

    def write_chunk(self, wavs, event):
        import numpy as np
        i, data, t, frames = event
        arr = np.frombuffer(data, dtype="<i2").reshape(frames, self.channels[i])
        mono = arr.mean(axis=1, dtype=np.float32)
        self.peaks[i] = max(self.peaks[i], min(100, int(np.abs(mono).max() / 327.68)))
        # A silent WASAPI output may omit buffers. Preserve its timeline.
        missing = round((t - self.start) * self.rates[i]) - frames - self.written[i]
        if missing > self.rates[i] * 0.20:
            while missing > 0:
                n = min(missing, self.rates[i])
                wavs[i].writeframesraw(bytes(n * 2))
                self.written[i] += n
                missing -= n
        wavs[i].writeframesraw(mono.astype("<i2").tobytes())
        self.written[i] += frames

    def capture(self, paths, notify, heartbeat):
        import numpy  # pre-load before streams start
        with ExitStack() as files:
            wavs = []
            with ExitStack() as opened:
                streams = []
                for i, d in enumerate(self.devices):
                    current = self.host.get_device_info_by_index(int(d["index"]))
                    if (fingerprint(current) != fingerprint(d) or
                            bool(current["isLoopbackDevice"]) != bool(i)):
                        raise RuntimeError("Aygıt değişti. Listeyi yenile.")
                    wav = files.enter_context(wave.open(str(paths[i]), "wb"))
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(self.rates[i])
                    wavs.append(wav)
                    stream = self.host.open(format=self.pa.paInt16, input=True,
                        rate=self.rates[i], channels=self.channels[i],
                        input_device_index=int(d["index"]), start=False,
                        frames_per_buffer=1024, stream_callback=self.callback(i))
                    opened.callback(stream.close)
                    streams.append(stream)
                if self.stop.is_set() or monotonic() - heartbeat() > 3:
                    return False
                self.start = monotonic()
                notify("record", self.start)
                for stream in streams:
                    if not self.stop.is_set():
                        stream.start_stream()
                last = self.start
                while not self.stop.is_set():
                    try:
                        self.write_chunk(wavs, self.queue.get(timeout=.08))
                    except Empty:
                        pass
                    now = monotonic()
                    if now - last >= .2 and not self.stop.is_set():
                        notify("peaks", tuple(self.peaks))
                        self.peaks = [0, 0]
                        last = now
                        if now - self.start >= MAX_SECONDS:
                            self.stop.set()
                            notify("warn", "60 dakika sınırında otomatik durdu.")
                        elif now - heartbeat() > 3:
                            self.fault = "Pencere yanıt vermedi. Kayıt durdu."
                            self.stop.set()
                        elif not all(s.is_active() for s in streams):
                            self.fault = "Ses aygıtı koptu veya akış durdu."
                            self.stop.set()
                        elif shutil.disk_usage(paths[0].parent).free < RESERVE:
                            self.fault = "Disk alanı azaldı. Kayıt durdu."
                            self.stop.set()
            # Both streams are closed before draining, ASR, or UI dialogs.
            while not self.queue.empty():
                self.write_chunk(wavs, self.queue.get_nowait())
        if self.fault:
            notify("warn", self.fault + " Not eksik olabilir.")
        for i, frames in enumerate(self.written):
            if not frames:
                notify("warn", "Mikrofondan hiç veri gelmedi. Giriş aygıtını ve mikrofon iznini kontrol et."
                       if i == 0 else "Sistem kanalından hiç veri gelmedi. Seçili çıkışta ses çalmadıysa "
                       "bu beklenebilir. Karşı tarafı duyduysan uygulama ile aynı çıkışı seçtiğini kontrol et.")
        return any(self.written)


def run(devices, keep, consent, stop, notify, heartbeat, *, base=notes.RAW,
        backend=None, recognize=notes.transcribe, preflight=notes.verify_model):
    result = ""
    warnings = []
    folder = None
    def report(kind, payload):
        if kind == "warn":
            warnings.append(payload)
        else:
            notify(kind, payload)
    try:
        if not consent:
            raise PermissionError("Katılımcı onayı gerekli.")
        if stop.is_set():
            return
        preflight()
        if backend is None:
            import pyaudiowpatch as backend
        base.mkdir(parents=True, exist_ok=True)
        if base.is_junction() or base.is_symlink():
            raise OSError("Yerel ses dizini yönlendirilmiş.")
        if shutil.disk_usage(base).free < 2 * 1024**3:
            raise OSError("En az 2 GB yerel boş alan gerekli.")
        if stop.is_set():
            return
        session = base / (datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:12])
        session.mkdir()
        folder = session
        paths = [session / name for name in ("mic.wav", "system.wav")]
        with backend.PyAudio() as host:
            engine = Streams(host, backend, devices, stop)
            captured = engine.capture(paths, report, heartbeat)
        notify("closed", None)
        if captured:
            lines = recognize(paths, progress=lambda s: notify("progress", s))
            result = notes.render(lines)
        else:
            warnings.append("Ses işlenmedi.")
    except Exception as exc:
        warnings.append(f"{type(exc).__name__}: {str(exc)[:230]}")
    finally:
        stop.set()
        if folder is not None and not keep:
            try:
                notes.remove_session(folder)
                folder = None
            except OSError as exc:
                warnings.append(f"Geçici ses dosyaları silinemedi: {exc}")
        notify("done", (result, warnings, str(folder) if folder else ""))
