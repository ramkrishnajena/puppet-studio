"""IndicF5 (ai4bharat/IndicF5, MIT) for the voice test page and for characters: speaks in the voice of a short sample clip.

On Macs with Apple Silicon, and on Windows with an NVIDIA card. The Mac tools live in .venv-indicf5. Windows uses the
PyTorch of the natural voices in .venv, and keeps only two small files in .venv-indicf5. The model runs in a helper program
(indicf5_worker.py) that closes itself when it is not used. Set it up with setup_indicf5.py or the button on the page.
A character's voice is written "f5:cv_ab12|what is said in that clip", see f5_split in run.py.
"""
import hashlib
import importlib.util
import json
import os
import platform
import queue
import shutil
import subprocess
import sys
import threading
import time

from .hinglish import to_devanagari
from .parler import parts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, ".venv-indicf5")
WIN = os.name == "nt"
PY = sys.executable if WIN else os.path.join(ENV, "bin", "python")
READY = os.path.join(ENV, "ready.json")
LOG = os.path.join(ENV, "worker.log")
IDLE = 120  # seconds without a line before the helper closes


def supported():
    return shutil.which("nvidia-smi") is not None if WIN else sys.platform == "darwin" and platform.machine() == "arm64"


def _ready():
    try:
        with open(READY, encoding="utf-8") as f:
            r = json.load(f)
        return r if os.path.isfile(os.path.join(r["model"], "model.safetensors")) and os.path.isdir(r["vocoder"]) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def available():
    return supported() and os.path.isfile(PY) and _ready() is not None and (not WIN or importlib.util.find_spec("torch") is not None)


def sample_clip():
    """The example clip that comes with the model."""
    r = _ready()
    p = r and os.path.join(r["model"], "prompts", "PAN_F_HAPPY_00001.wav")
    return p if p and os.path.isfile(p) else None


_lock = threading.RLock()
_proc = None
_out = None
_used = 0.0


def stop():
    """Close the helper and give its memory back. Waits for a line that is being made."""
    global _proc
    with _lock:
        if _proc is not None:
            try:
                _proc.stdin.close()
                _proc.wait(5)
            except Exception:
                _proc.kill()
                _proc.wait()
            _proc = None


def kill():
    if _proc is not None and _proc.poll() is None:
        _proc.kill()


def _reader(pipe, q):
    for line in pipe:
        q.put(line)
    q.put(None)


def _answer(proc, q, seconds):
    try:
        line = q.get(timeout=seconds)
    except queue.Empty:
        proc.kill()
        raise RuntimeError("it took too long")
    if line is None:
        raise RuntimeError("the voice program closed, perhaps because memory ran out")
    r = json.loads(line)
    if not r.get("ok"):
        raise RuntimeError(r.get("error") or "unknown problem")
    return r


def _idle(proc):
    while proc.poll() is None:
        time.sleep(5)
        with _lock:
            if proc is _proc and time.time() - _used > IDLE:
                return stop()


def _start():
    global _proc, _out
    if _proc is not None and _proc.poll() is None:
        return
    r = _ready()
    with open(LOG, "w", encoding="utf-8") as log:
        _proc = subprocess.Popen([PY, os.path.join(ROOT, "studio", "indicf5_worker.py"), r["model"], r["vocoder"]],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True, encoding="utf-8",
                                 env={**os.environ, "PYTHONUTF8": "1"}, creationflags=0x08000000 if WIN else 0)
    _out = queue.Queue()
    threading.Thread(target=_reader, args=(_proc.stdout, _out), daemon=True).start()
    try:
        _answer(_proc, _out, 600)
    except Exception:
        stop()
        raise
    threading.Thread(target=_idle, args=(_proc,), daemon=True).start()


def speak(text, ref_wav, ref_text, out_path, speed=1.0):
    """Make one clip in the voice of ref_wav. ref_text is exactly what is said in it."""
    global _used
    pieces = []
    for p in parts(to_devanagari(text)):
        pieces.append(p if p[-1] in ".!?।," else p + ".")
    ref_text = to_devanagari(ref_text)
    seed = int(hashlib.sha1(ref_text.encode("utf-8")).hexdigest()[:7], 16)
    with _lock:
        _used = time.time()
        _start()
        _proc.stdin.write(json.dumps({"text": pieces, "ref": os.path.abspath(ref_wav), "ref_text": ref_text, "seed": seed, "speed": speed,
                                      "out": os.path.abspath(out_path)}) + "\n")
        _proc.stdin.flush()
        try:
            return _answer(_proc, _out, 900)["seconds"]
        finally:
            _used = time.time()


# ---- one-time setup started from the page ----
SETUP = {"running": False, "done": False, "ok": False, "step": "", "log": []}


def setup_state():
    return {**SETUP, "log": SETUP["log"][-14:], "ready": available(), "supported": supported()}


def start_setup():
    if SETUP["running"] or not supported():
        return
    SETUP.update(running=True, done=False, ok=False, step="Starting", log=[])

    def work():
        ok = False
        try:
            p = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "setup_indicf5.py")], cwd=ROOT, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                 env={**os.environ, "PYTHONUTF8": "1"}, creationflags=0x08000000 if WIN else 0)
            for line in p.stdout:
                line = line.rstrip()
                if line.startswith("== "):
                    SETUP["step"] = line[3:]
                elif line:
                    SETUP["log"].append(line[-300:])
                    del SETUP["log"][:-200]
            ok = p.wait() == 0
        except Exception as e:
            SETUP["log"].append(str(e))
        ok = ok and available()
        SETUP.update(running=False, done=True, ok=ok, step="Done" if ok else "Stopped")

    threading.Thread(target=work, daemon=True).start()
