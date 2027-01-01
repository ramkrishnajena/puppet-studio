"""Voices (Piper) and audio/video mixing (ffmpeg) for Puppet Studio. Runs only on your computer."""
import os
import re
import shutil
import subprocess
import sys
import threading
import wave

from .hinglish import to_devanagari

# Downloaded on start. Only Hindi: any other Piper voice downloads the first time a character uses it.
DEFAULT_VOICES = ["hi_IN-rohan-medium", "hi_IN-pratham-medium", "hi_IN-priyamvada-medium"]

RATE = 44100
_voices = {}
_lock = threading.Lock()


def ffmpeg_path():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def piper_ok():
    try:
        _piper()
        return True
    except Exception:
        return False


def _piper():
    try:
        from piper_tts import PiperVoice  # piper-tts 1.4 and newer
    except ImportError:
        from piper import PiperVoice  # older piper-tts
    return PiperVoice


def installed_voices(voices_dir):
    if not os.path.isdir(voices_dir):
        return []
    return sorted(f[:-5] for f in os.listdir(voices_dir) if f.endswith(".onnx"))


def voice_catalog():
    """All Piper voices, from the internet list that Piper itself uses. None if offline."""
    try:
        try:
            from piper_tts.download_voices import get_voices
        except ImportError:
            from piper.download_voices import get_voices
        data = get_voices()
        out = []
        for key, v in data.items():
            lang = v.get("language", {})
            out.append({"key": key, "lang": lang.get("name_english", ""), "region": lang.get("country_english", ""),
                        "code": lang.get("code", ""), "quality": v.get("quality", "")})
        return sorted(out, key=lambda x: (x["lang"], x["key"]))
    except Exception:
        return None


def ensure_voice(name, voices_dir):
    os.makedirs(voices_dir, exist_ok=True)
    path = os.path.join(voices_dir, name + ".onnx")
    if os.path.isfile(path):
        return path
    # First use of this voice: Piper downloads it once (needs internet that one time).
    r = subprocess.run([sys.executable, "-m", "piper.download_voices", name], cwd=voices_dir,
                       capture_output=True, text=True)
    if not os.path.isfile(path):
        # The name may differ slightly (like another quality). Look for the closest one in Piper's list.
        prefix = "-".join(name.split("-")[:2]) + "-"
        cat = [v["key"] for v in (voice_catalog() or []) if v["key"].startswith(prefix)]
        for q in ("medium", "high", "low", "x_low"):
            for key in cat:
                if key.endswith(q):
                    alt = os.path.join(voices_dir, key + ".onnx")
                    if not os.path.isfile(alt):
                        subprocess.run([sys.executable, "-m", "piper.download_voices", key], cwd=voices_dir,
                                       capture_output=True, text=True)
                    if os.path.isfile(alt):
                        return alt
    if not os.path.isfile(path):
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-1:] or [""]
        raise RuntimeError(f'Could not download voice "{name}". Check the name and your internet. {tail[0]}')
    return path


def _voice(name, voices_dir):
    with _lock:
        v = _voices.get(name)
        if v is None:
            v = _voices[name] = _piper().load(ensure_voice(name, voices_dir))
        return v


def speak(text, voice, out_path, voices_dir, speed=1.0):
    """Make one voice clip as a WAV file. Returns its length in seconds."""
    if os.environ.get("PUPPET_FAKE_VOICE"):  # test mode: a beep instead of a voice
        run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=440:duration={0.25 + 0.06 * len(text):.2f}", "-ar", "22050", out_path])
        return wav_seconds(out_path)
    if voice.startswith("hi"):
        text = to_devanagari(text)  # Hindi voices read Hindi script, so Roman Hinglish is converted first
    v = _voice(voice, voices_dir)
    tmp = out_path + ".part"
    with wave.open(tmp, "wb") as wf:
        if speed == 1:
            v.synthesize_wav(text, wf)
        else:
            from piper import SynthesisConfig
            v.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=(getattr(v.config, "length_scale", None) or 1.0) / speed))
    os.replace(tmp, out_path)
    return wav_seconds(out_path)


def wav_seconds(path):
    try:
        with wave.open(path, "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 0.0


def prepare_default_voices(voices_dir, log=print):
    """Download the default voices in the background on first start, so the first Hear is quick."""
    for name in DEFAULT_VOICES:
        try:
            if not os.path.isfile(os.path.join(voices_dir, name + ".onnx")):
                log(f"  Downloading voice {name} (one time)...")
                ensure_voice(name, voices_dir)
                log(f"  Voice {name} is ready.")
        except Exception as e:
            log(f"  Could not download {name} now: {str(e)[:120]}. It will try again when that voice is used.")


def run_ffmpeg(args):
    exe = ffmpeg_path()
    if not exe:
        raise RuntimeError("ffmpeg was not found. Run: pip install imageio-ffmpeg")
    r = subprocess.run([exe, "-y", "-loglevel", "error"] + args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + (r.stderr or "")[-600:])


def mix(clips, total, out_path):
    """clips: list of (path, start_seconds, volume). Writes one stereo WAV of `total` seconds."""
    total = max(0.5, float(total))
    args = ["-f", "lavfi", "-t", f"{total:.3f}", "-i", f"anullsrc=r={RATE}:cl=stereo"]
    parts = []
    for i, (path, start, vol) in enumerate(clips, start=1):
        args += ["-i", path]
        ms = max(0, int(round(float(start) * 1000)))
        parts.append(f"[{i}:a]aformat=sample_rates={RATE}:channel_layouts=stereo,adelay={ms}|{ms},volume={float(vol):.2f}[c{i}]")
    labels = "[0:a]" + "".join(f"[c{i}]" for i in range(1, len(clips) + 1))
    parts.append(f"{labels}amix=inputs={len(clips) + 1}:duration=first:dropout_transition=0:normalize=0[mix]")
    run_ffmpeg(args + ["-filter_complex", ";".join(parts), "-map", "[mix]", "-t", f"{total:.3f}", out_path])


def full_range(video_path):
    """True when the recording says its colours use the full 0-255 range, as Chrome's recordings do."""
    exe = ffmpeg_path()
    if not exe:
        return False
    r = subprocess.run([exe, "-hide_banner", "-i", video_path], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    return bool(re.search(r"Video:.*\(pc\b", r.stderr or ""))


def merge(video_path, audio_path, out_path):
    # Chrome's 1080p encoder says "full range" only in the MP4 header, not in the video itself. Without this the colours come out too bright.
    fix = "setparams=range=pc," if full_range(video_path) else ""
    base = ["-i", video_path, "-i", audio_path, "-map", "0:v:0", "-map", "1:a:0",
            "-vf", fix + "fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2:out_range=tv"]
    tail = ["-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_path]
    try:
        run_ffmpeg(base + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium"] + tail)
    except RuntimeError:
        run_ffmpeg(base + ["-c:v", "mpeg4", "-q:v", "3"] + tail)
