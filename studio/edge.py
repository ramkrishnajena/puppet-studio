"""Microsoft Edge voices, through the edge-tts package. FOR TESTING ONLY.

This is an unofficial way to use the voices of Microsoft's Edge browser. It needs the internet, every line is sent to
Microsoft, it can stop working any day, and it is not clearly allowed for monetized videos.
A voice is written "edge:hi-IN-SwaraNeural". How one line is spoken comes after ||, as with every other voice.
Edge has no Odia voices: they are not in its list, and it refuses them when asked by name.
"""
import importlib.util
import os
import time

from .audio import run_ffmpeg, wav_seconds
from .hinglish import to_devanagari

NAMES = {"hi-IN-SwaraNeural": ("Swara", "female", "Hindi"), "hi-IN-MadhurNeural": ("Madhur", "male", "Hindi"),
         "en-IN-NeerjaNeural": ("Neerja", "female", "English"), "en-IN-PrabhatNeural": ("Prabhat", "male", "English")}
SPARE = {"hi-IN-SwaraNeural": "hi_IN-priyamvada-medium", "hi-IN-MadhurNeural": "hi_IN-rohan-medium",
         "en-IN-NeerjaNeural": "en_US-amy-medium", "en-IN-PrabhatNeural": "en_US-ryan-medium"}
WARNING = "Microsoft Edge voices are for testing only: an unofficial, online service that is not clearly allowed for monetized videos."


def available():
    return importlib.util.find_spec("edge_tts") is not None


def status():
    return {"ready": available(), "names": [[k, *v] for k, v in NAMES.items()], "warning": WARNING}


def spare(voice):
    """The Piper voice that speaks when this one can't."""
    return SPARE.get(voice[5:], "hi_IN-rohan-medium")


def speak(text, voice, out_path):
    """Make one clip. Returns seconds."""
    name = voice[5:]
    if name not in NAMES:
        raise ValueError(f'"{name}" is not one of the Edge voices in the app')
    import edge_tts
    if NAMES[name][2] == "Hindi":
        text = to_devanagari(text)
    mp3, tmp = out_path + ".mp3", out_path + ".part.wav"
    try:
        for again in (True, False):  # the service sometimes closes the connection for no reason, so it is asked twice
            try:
                edge_tts.Communicate(text, name, connect_timeout=10, receive_timeout=30).save_sync(mp3)
                break
            except Exception as e:
                if not again:
                    raise RuntimeError(f"Microsoft's service gave no voice, check the internet and try again: {type(e).__name__}") from e
                time.sleep(1)
        run_ffmpeg(["-i", mp3, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", tmp])
        os.replace(tmp, out_path)
    finally:
        for p in (mp3, tmp):
            if os.path.isfile(p):
                os.remove(p)
    return wav_seconds(out_path)
