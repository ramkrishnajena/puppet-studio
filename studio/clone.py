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


# Chatterbox often goes on after the last word: mumbling, noise, or the sentence once more. It follows which letter it is speaking
# (AlignmentStreamAnalyzer), 25 times a second, so it is stopped soon after the last one, and the clip is cut where that word has faded.
STEP = 25  # speech tokens in a second
AFTER = 20  # tokens it may still make after reaching the end of the text


def _stop_in_time():
    from chatterbox.models.t3.inference.alignment_stream_analyzer import AlignmentStreamAnalyzer as A
    if hasattr(A, "puppet_step"):
        return
    A.puppet_step = A.step

    def step(self, logits, next_token=None):
        own = logits.clone()
        logits = self.puppet_step(logits, next_token=next_token)
        if self.completed_at is None and logits[..., self.eos_idx].max() > 2 ** 14 and not (len(self.generated_tokens) == 8 and len(set(self.generated_tokens)) == 1):
            # Chatterbox stops as soon as one sound comes twice in a row, which a long vowel does too: the sentence would end in the middle
            logits = own
            logits[..., self.eos_idx] = -2 ** 15
        if self.completed_at is not None and self.alignment.shape[0] - self.completed_at >= AFTER:
            logits = -(2 ** 15) * logits.new_ones(logits.shape)
            logits[..., self.eos_idx] = 2 ** 15
        return logits

    A.step = step


def _drop_old_hooks(m):
    """Chatterbox adds hooks to its model for every line and never takes them away, so each line would be slower than the one before."""
    for layer in getattr(getattr(m.t3, "tfmr", None), "layers", ()):
        layer.self_attn._forward_hooks.clear()


def cut_tail(data, rate, done):
    """data without what comes after the last word. done: the second at which the model reached the end of the text."""
    import numpy as np
    n = int(rate * 0.04)
    level = np.array([np.sqrt(np.mean(data[i:i + n] ** 2)) for i in range(0, len(data) - n + 1, n)])
    first = int(done / 0.04)
    if first >= len(level) or not level[:first].size:
        return data
    quiet = level < np.sort(level[:first])[-max(1, first // 4):].mean() * 0.06  # 24 dB below the loud parts of the line
    end = next((k for k in range(first, len(level) - 2) if quiet[k:k + 3].all()), None)
    if end is None:  # no pause after the last word: the softest spot shortly after it
        end = first + int(level[first:first + AFTER].argmin())
    out = data[:min(len(data), (end + 2) * n)].copy()
    fade = min(len(out), n)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


FILES = ("ve.pt", "t3_mtl23ls_v2.safetensors", "s3gen.pt", "grapheme_mtl_merged_expanded_v1.json", "conds.pt", "Cangjie5_TC.json")


def _stay_offline():
    """Chatterbox asks Hugging Face for a newer model at every start. On a bad connection that waits for minutes with nothing on the screen,
    so it is not asked when the whole model is on this computer already."""
    from huggingface_hub import constants, try_to_load_from_cache
    if all(isinstance(try_to_load_from_cache("ResembleAI/chatterbox", x), str) for x in FILES):
        os.environ["HF_HUB_OFFLINE"] = "1"
        constants.HF_HUB_OFFLINE = True


def _get():
    global _model
    with _lock:
        if _model is None:
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            for prepare in (_stay_offline, _stop_in_time):
                try:
                    prepare()
                except Exception:
                    pass  # another version of Chatterbox: it works as before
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


def speak(text, ref_wav, out_path, language="hi", expressive=0.5, cfg=0.5, seed=None):
    """Make one clip in the voice of ref_wav (or in Chatterbox's own built-in voice when ref_wav is None). Returns seconds.
    The same seed gives the same clip again, so that two settings can be compared."""
    if language == "hi":
        text = to_devanagari(text)
    m = _get()
    with _lock:
        _drop_old_hooks(m)
        if seed is not None:
            import torch
            torch.manual_seed(int(seed))
        if ref_wav:
            wav = m.generate(text, language_id=language, audio_prompt_path=ref_wav,
                             exaggeration=float(expressive), cfg_weight=float(cfg))
        else:
            wav = m.generate(text, language_id=language, exaggeration=float(expressive), cfg_weight=float(cfg))
        done = getattr(getattr(getattr(m.t3, "patched_model", None), "alignment_stream_analyzer", None), "completed_at", None)
    data = wav.squeeze().detach().cpu().numpy()
    import numpy as np
    if done:
        data = cut_tail(data, m.sr, done / STEP)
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
