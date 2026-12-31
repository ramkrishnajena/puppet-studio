"""Custom voices: speak in a voice copied from a short recording, on this computer.

Uses Chatterbox Multilingual by Resemble AI (MIT license, which allows commercial use;
it supports Hindi and 22 other languages). It adds an inaudible watermark to what it makes.
This part is optional and needs the extra setup (setup_custom_voices_*). Without it,
Puppet Studio uses the normal Piper voices.

Only use your own voice, or a voice whose owner has given you permission.
"""
import os
import threading
import wave

from .hinglish import to_devanagari

# Macs: hand unused graphics memory back early. With the normal limits an 8 GB Mac runs out of memory
# in the middle of a line and fills the disk with swap. Must be set before torch is imported.
os.environ.setdefault("PYTORCH_MPS_HIGH_WATERMARK_RATIO", "0.9")
os.environ.setdefault("PYTORCH_MPS_LOW_WATERMARK_RATIO", "0.6")

_model = None
_device = None
_lock = threading.Lock()


def available():
    try:
        import chatterbox.mtl_tts  # noqa: F401
        return True
    except Exception:
        return False


def device():
    global _device
    if _device:
        return _device
    try:
        import torch
        if torch.cuda.is_available():
            _device = "cuda"
        elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            _device = "mps"
        else:
            _device = "cpu"
    except Exception:
        _device = "none"
    return _device


def _get():
    global _model
    with _lock:
        if _model is None:
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            try:
                _model = ChatterboxMultilingualTTS.from_pretrained(device=device())
            except Exception:
                if device() == "mps":  # some Macs: fall back to the CPU
                    globals()["_device"] = "cpu"
                    _model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
                else:
                    raise
        return _model


def unload():
    """Give the memory back when another big voice has to load. Waits for a line that is being made."""
    global _model
    with _lock:
        if _model is None:
            return
        _model = None
        import gc
        import torch
        gc.collect()
        if device() == "cuda":
            torch.cuda.empty_cache()
        elif device() == "mps":
            torch.mps.empty_cache()


def speak(text, ref_wav, out_path, language="hi", expressive=0.5, cfg=0.5):
    """Make one clip in the voice of ref_wav (or in Chatterbox's own built-in voice when ref_wav is None). Returns seconds."""
    if language == "hi":
        text = to_devanagari(text)
    m = _get()
    with _lock:
        if ref_wav:
            wav = m.generate(text, language_id=language, audio_prompt_path=ref_wav,
                             exaggeration=float(expressive), cfg_weight=float(cfg))
        else:
            wav = m.generate(text, language_id=language, exaggeration=float(expressive), cfg_weight=float(cfg))
    data = wav.squeeze().detach().cpu().numpy()
    import numpy as np
    pcm = (np.clip(data, -1, 1) * 32767).astype("<i2").tobytes()
    tmp = out_path + ".part"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(m.sr))
        w.writeframes(pcm)
    os.replace(tmp, out_path)
    return len(data) / float(m.sr)


# ---- one-time setup started from the page (Audio tab) ----
SETUP = {"running": False, "done": False, "ok": False, "step": "", "log": []}


def _run(cmd):
    import subprocess
    SETUP["log"].append("$ " + " ".join(cmd))
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    for line in p.stdout:
        line = line.rstrip()
        if line:
            SETUP["log"].append(line[-300:])
            del SETUP["log"][:-200]
    return p.wait() == 0


# PyTorch 2.6 (what Chatterbox asks for) was never made for Python 3.14, where Chatterbox asks for 2.9 or later
TORCH = [f"{name}=={v}; python_version {when} '3.14'" for v, when in (("2.6.0", "<"), ("2.9.1", ">=")) for name in ("torch", "torchaudio")]


def setup_steps():
    """The same steps as setup_custom_voices_windows.bat / _mac.command."""
    import shutil
    import sys
    py = sys.executable
    steps = []
    if sys.platform.startswith("win") and shutil.which("nvidia-smi"):
        steps.append(("Downloading PyTorch for your NVIDIA card (about 2.5 GB)",
                      [py, "-m", "pip", "install", *TORCH, "--index-url", "https://download.pytorch.org/whl/cu126"]))
    # setuptools before 81: later ones have no pkg_resources, which Chatterbox's watermark package needs
    steps.append(("Installing Chatterbox (MIT license)", [py, "-m", "pip", "install", "chatterbox-tts", "setuptools<81"]))
    steps.append(("Downloading the voice model (about 2 GB, once)",
                  [py, "-c", "from chatterbox.mtl_tts import ChatterboxMultilingualTTS as M; M.from_pretrained(device='cpu'); print('model ready')"]))
    return steps


def start_setup():
    if SETUP["running"]:
        return SETUP
    SETUP.update(running=True, done=False, ok=False, step="Starting", log=[])

    def work():
        ok = True
        try:
            for label, cmd in setup_steps():
                SETUP["step"] = label
                if not _run(cmd):
                    ok = False
                    SETUP["log"].append("This step failed. Check your internet connection and try again.")
                    break
        except Exception as e:  # pip missing, no permission, and so on
            ok = False
            SETUP["log"].append(str(e))
        import importlib
        importlib.invalidate_caches()
        global _device
        _device = None
        SETUP.update(running=False, done=True, ok=ok and available(), step="Done" if ok else "Stopped")

    threading.Thread(target=work, daemon=True).start()
    return SETUP
