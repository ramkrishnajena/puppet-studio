#!/usr/bin/env python3
"""Puppet Studio - local version.

Start:  python run.py
Then Chrome opens http://127.0.0.1:8765 by itself.
Everything (projects, uploads, voices, videos) stays in the "data" folder on this computer.
"""
import argparse
import hashlib
import json
import mimetypes
import os
import re
import sys
import threading
import time
import uuid
import webbrowser
import zipfile
import io
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from studio import audio  # noqa: E402
from studio.db import DB  # noqa: E402
from studio import clone  # noqa: E402
from studio import balance  # noqa: E402
from studio import parler  # noqa: E402
from studio import indicf5  # noqa: E402
from studio import edge  # noqa: E402
from studio import sarvam  # noqa: E402
from studio import eleven  # noqa: E402
from studio import hinglish  # noqa: E402
from studio import tone  # noqa: E402
from studio import guide  # noqa: E402
from studio import look25  # noqa: E402

WEB = os.path.join(ROOT, "web")
BUILTIN_SOUNDS = os.path.join(ROOT, "sounds")
DATA = os.path.join(ROOT, "data")
DIRS = {k: os.path.join(DATA, k) for k in ("uploads", "sounds", "voices", "voices_custom", "renders", "work", "motions")}
for d in DIRS.values():
    os.makedirs(d, exist_ok=True)
db = DB(os.path.join(DATA, "puppet_studio.db"))
IMPORTED = db.import_old_files(os.path.join(DATA, "projects"))

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SAFE_FILE = re.compile(r"^[A-Za-z0-9 _.()-]{1,120}$")
mimetypes.add_type("video/webm", ".webm")
mimetypes.add_type("audio/wav", ".wav")
# Windows can have other types for these in its registry, and then the browser refuses the 3D files
for _ext, _type in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".wasm", "application/wasm"), (".glb", "model/gltf-binary"), (".vrm", "model/gltf-binary"), (".gltf", "model/gltf+json")):
    mimetypes.add_type(_type, _ext)


def update_guide():
    """New characters go into AI-STORY-GUIDE.md by themselves. A problem here never stops a character from being saved."""
    try:
        added = guide.sync(os.path.join(ROOT, "AI-STORY-GUIDE.md"), db.library(), DIRS["uploads"])
        if added:
            print("  AI-STORY-GUIDE.md: added " + ", ".join(added))
    except Exception as e:
        print(f"  AI-STORY-GUIDE.md was not updated: {e}")


def safe_name(name, default="file"):
    name = os.path.basename(name or "").strip()
    name = re.sub(r"[^A-Za-z0-9 _.()-]+", "_", name)[:120].strip(" .") or default
    return name


def sound_path(name):
    if not SAFE_FILE.match(name or "") or name.startswith("."):
        return None
    for d in (DIRS["sounds"], BUILTIN_SOUNDS):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            return p
    return None


def list_sounds():
    mine = sorted(f for f in os.listdir(DIRS["sounds"]) if not f.startswith("."))
    built = sorted(f for f in os.listdir(BUILTIN_SOUNDS) if f.endswith((".wav", ".mp3"))) if os.path.isdir(BUILTIN_SOUNDS) else []
    return {"mine": mine, "builtin": [b for b in built if b not in mine]}


# ---- how one line is spoken: "Ravi (gusse mein): ..." reaches the server as "<voice>||gusse mein" ----
SPEEDS = {"very slowly": 0.72, "slowly": 0.85, "fast": 1.18, "very fast": 1.35}


def speed_of(how):
    return SPEEDS.get(parler.delivery(how)[0].get("pace"), 1.0)


def acting(voice, how, bal=None):
    """(expressive, cfg) for Chatterbox. It has no words for feelings, only how strongly and how steadily it speaks.
    bal: settings to use for a copied voice instead of its saved ones."""
    got, _ = parler.delivery(how)
    normal = 0.8 if voice.endswith("-lively") else 0.5
    feel, cfg = got.get("tone", ""), 0.5
    strong = got.get("volume") == "loud" or any(w in feel for w in ("angry", "scared", "surprised", "excited", "desperate", "tearful", "urgent"))
    quiet = got.get("volume") in ("soft", "whispering") or any(w in feel for w in ("sad", "calm", "gentle", "tired", "shy", "monotone", "relieved"))
    level = normal
    if strong:
        level, cfg = max(normal, 0.95), 0.35
    elif quiet:
        level = 0.35
    elif feel:
        level = max(normal, 0.75)
    if "slow" in got.get("pace", ""):
        cfg = 0.3
    elif "fast" in got.get("pace", ""):
        cfg = 0.65
    if voice.startswith("clone:"):
        bal = bal or balance_of(voice[6:])
        if bal["on"]:  # far from the normal values it stops sounding like the person
            level, cfg = min(0.75, round(0.5 + (level - 0.5) * bal["feel"], 3)), max(0.4, round(0.5 + (cfg - 0.5) * bal["feel"], 3))
    return level, cfg


MEASURED = {}  # clip: what tone.measure() said, so that a clip is measured once


def measured(path):
    k = (path, os.path.getmtime(path))
    if k not in MEASURED:
        MEASURED[k] = tone.measure(path)
    return MEASURED[k]


def home_of(path, text, voice, letters, bal=None):
    """How this voice speaks this line without a tone: (pitch, seconds per letter, loudness), and that clip if there is one.
    None for the voices that speak a line the same way every time, so nothing has to be put right."""
    base = parler.split_how(voice)[0]
    if not os.path.basename(path).startswith(("parler_", "nat_", "clone_")) or os.environ.get("PUPPET_FAKE_VOICE"):
        return None, None
    normal = clip_path(text, base, bal)
    if normal != path and os.path.isfile(normal):
        hz, secs, loud = measured(normal)
        return (hz and round(hz, 1), round(secs / letters, 4), round(loud, 1)), normal
    if base.startswith("clone:"):
        ref = os.path.join(DIRS["voices_custom"], (db.custom_voice(base[6:]) or {}).get("file") or "-")
        hz = measured(ref)[0] if os.path.isfile(ref) else None
        bal = bal or balance_of(base[6:])
        if hz and bal["on"]:
            hz *= 2 ** (bal["pitch"] / 12)
        return (hz and round(hz, 1), None, None), None
    name, _, desc = base.partition("|")
    hz, pace, loud = tone.HOME.get(name, (None, None, None))
    if desc and set(parler.traits(desc)) & {"pitch", "age", "pace", "volume"}:  # "bhaari awaaz" is not the usual pitch of the voice
        return (None, None, None), None
    return (hz, pace, loud), None


def toned(path, text, voice, bal=None):
    """The clip with the tone of the line made easy to hear (studio/tone.py). path is what the voice model made; it is kept, so this takes no time."""
    name = os.path.basename(path)
    if name.startswith("eleven_") and eleven.split(parler.split_how(voice)[0])[1]:
        return path  # Eleven v3 acts the tone itself, from its audio tag
    if name.startswith("clone_"):
        base, how = parler.split_how(voice)
        bal = bal or balance_of(base[6:])
        if bal["on"]:
            return toned_gently(path, parler.delivery(how)[0], bal["feel"])
    e = tone.effect(parler.delivery(parler.split_how(voice)[1])[0], paced=name.startswith(("tts_", "f5_", "eleven_")))  # Piper, IndicF5 and ElevenLabs are asked for the speed itself
    if not e:
        return path
    letters = max(1, len(re.sub(r"\W", "", hinglish.to_devanagari(text))))
    home, normal = home_of(path, text, voice, letters, bal)
    out = os.path.join(DIRS["work"], "tone_" + hashlib.sha1(f"{name}\n{tone.key(e, home)}".encode("utf-8")).hexdigest()[:16] + ".wav")
    if not os.path.isfile(out) or os.path.getmtime(out) < os.path.getmtime(path):
        if home:
            fit, near = tone.aim(measured(path), e, home, letters)
            if near or not normal:
                e = fit
            else:
                path = normal  # the model went too far the wrong way, so the tone is put on the normal clip of this line
        tone.shape(path, out, e)
    return out


def toned_gently(path, got, feel):
    """toned() for a copied voice with balance on. The pitch is moved without changing the character of the voice, and from where the model
    put it: all its clips are close to the recording already."""
    e = tone.gentle(got, feel)
    if not e:
        return path
    out = os.path.join(DIRS["work"], "tone_" + hashlib.sha1(f"{os.path.basename(path)}\ngentle{tone.GENTLE},{feel}:{tone.key(e)}".encode("utf-8")).hexdigest()[:16] + ".wav")
    if not os.path.isfile(out):
        src = path
        if e[0]:
            src = out + ".pitch.wav"
            a, rate = balance.read(path)
            balance.write(src, balance.shift(a, rate, 2 ** (e[0] / 12)), rate)
        tone.shape(src, out, (0, *e[1:]), press=False)
        if src != path:
            os.remove(src)
    return out


def how_note(voice, how):
    """What the page should say when a tone is not understood."""
    _, odd = parler.delivery(how)
    out = []
    if odd:
        out.append(f'"({how})": not understood, so left out: {", ".join(odd)}.')
    return " ".join(out)


def reads_hindi(voice):
    """True if Roman letters are turned into Hindi script before this voice reads them."""
    if voice.startswith("parler:"):
        return parler.split(voice)[0] not in parler.ODIA
    if voice.startswith("clone:"):
        return ((db.custom_voice(parler.split_how(voice)[0][6:]) or {}).get("language") or "hi") == "hi"
    return voice.startswith(("natural:", "hi", "edge:hi", "sarvam:", "eleven:"))


def eleven_settings(voice, how):
    return eleven.settings(parler.delivery(how)[0], speed_of(how), voice)


# ---- even voices (studio/balance.py): each copied voice has its settings in a small file next to its recording ----
def balance_file(vid):
    return os.path.join(DIRS["voices_custom"], vid + ".json")


def balance_of(vid):
    try:
        with open(balance_file(vid), encoding="utf-8") as f:
            return balance.settings(json.load(f))
    except (OSError, ValueError):
        return balance.settings()


def save_balance(vid, s):
    with open(balance_file(vid) + ".part", "w", encoding="utf-8") as f:
        json.dump(s, f)
    os.replace(balance_file(vid) + ".part", balance_file(vid))


def clean_ref(cv, s):
    """(the cleaned recording of a copied voice, what is known about it). Made once for each setting; the recording itself stays as it is."""
    name = "cref_" + hashlib.sha1(f"{cv['id']}\n{balance.VERSION}\n{s['clean']}\n{s['tone']}".encode("utf-8")).hexdigest()[:16]
    out, info = os.path.join(DIRS["work"], name + ".wav"), os.path.join(DIRS["work"], name + ".json")
    if not (os.path.isfile(out) and os.path.isfile(info)):
        said, start, end = balance.prepare(os.path.join(DIRS["voices_custom"], cv["file"]), out + ".part", s)
        with open(info, "w", encoding="utf-8") as f:
            json.dump({**said, "start": round(start, 1), "end": round(end, 1)}, f)
        os.replace(out + ".part", out)
    with open(info, encoding="utf-8") as f:
        return out, json.load(f)


def clone_line(text, cv, out, lang, act, s):
    """Speak one line in a copied voice, cleaned and evened out if that is switched on for it. Returns seconds."""
    if not s["on"]:
        return clone_speak(text, os.path.join(DIRS["voices_custom"], cv["file"]), out, lang, *act)
    ref = clean_ref(cv, s)[0]
    key = hashlib.sha1(f"{os.path.basename(ref)}\n{hinglish.respelt(text) if lang == 'hi' else ''}\n{text}\n{act}".encode("utf-8")).hexdigest()
    raw = os.path.join(DIRS["work"], f"craw_{key[:16]}.wav")  # what the model made: kept, so another pitch takes no time
    if not os.path.isfile(raw):
        clone_speak(text, ref, raw, lang, *act, int(key[:7], 16))
    secs = balance.finish(raw, out + ".part", s["pitch"])
    os.replace(out + ".part", out)
    return secs


def clip_path(text, voice, bal=None):
    """Where the clip of this line in this voice is kept. The name depends only on the text (and how it is spelt in Hindi) and the voice, so it is found again after a restart.
    bal: settings to use for a copied voice instead of its saved ones."""
    base, how = parler.split_how(voice)
    if voice.startswith("f5:"):
        return f5_path(text, *f5_split(base), speed_of(how))
    if voice.startswith("parler:"):
        voice = parler.clean(voice if parler.delivery(how)[0] else base)
    elif voice.startswith(("edge:", "sarvam:")):
        voice = base  # asked for once: the whole tone, speed too, is put on the finished clip
    elif voice.startswith("eleven:"):
        sets = eleven_settings(base, how)
        voice = f"{base}||{json.dumps(sets, sort_keys=True)}" if sets else base
    elif voice.startswith(("natural:", "clone:")):
        act = acting(base, how, bal)
        voice = base if act == acting(base, "", bal) else "%s||%s,%s" % (base, *act)
    else:
        voice = base if speed_of(how) == 1 else f"{base}||{speed_of(how)}"
    kind = "parler" if voice.startswith("parler:") else "nat" if voice.startswith("natural:") else "clone" if voice.startswith("clone:") else "edge" if voice.startswith("edge:") else "sarvam" if voice.startswith("sarvam:") else "eleven" if voice.startswith("eleven:") else "tts"
    new = hinglish.respelt(text) if reads_hindi(voice) else ""
    if kind in ("nat", "clone"):
        new += "\ncut"  # clips from before the cut in studio/clone.py have stray sounds after the last word, so they are made again
    if kind == "clone":
        bal = bal or balance_of(base[6:])
        if bal["on"]:
            new += f"\neven{balance.VERSION},{bal['clean']},{bal['tone']},{bal['pitch']}"
    key = hashlib.sha1((f"{voice}\n{text}" + (f"\n{new}" if new else "")).encode("utf-8")).hexdigest()[:16]
    return os.path.join(DIRS["work"], f"{kind}_{key}.wav")


def saved_clip(text, voice):
    """The clip that is already on disk for this line, in its tone, or None. Never loads a voice model."""
    voice = spoken_as(text, voice)[0]
    p = saved_voice(text, voice)
    return p and toned(p, text, voice)


def saved_voice(text, voice):
    p = clip_path(text, voice)
    if os.path.isfile(p):
        return p
    voice, how = parler.split_how(voice)
    if voice.startswith("natural:"):
        spare = None if clone.available() else "hi_IN-rohan-medium"
    elif voice.startswith("clone:"):
        cv = db.custom_voice(voice[6:])
        spare = None if cv and clone.available() else "en_US-lessac-medium" if (cv or {}).get("language") == "en" else "hi_IN-rohan-medium"
    elif voice.startswith("parler:"):
        spare = None if parler.available() else parler.spare(voice)
    elif voice.startswith("f5:"):
        spare = None if indicf5.available() else f5_spare(voice)
    elif voice.startswith("edge:"):
        spare = None if edge.available() else edge.spare(voice)
    elif voice.startswith("sarvam:"):
        spare = None if sarvam.available() else sarvam.spare(voice)
    elif voice.startswith("eleven:"):
        spare = None if eleven.available() else eleven.spare(voice)
    else:
        spare = None
    if spare and voice.startswith("parler:"):
        text = parler.spare_text(text, voice)
    p = spare and clip_path(text, parler.with_how(spare, how))  # the voice that speaks when this one is not set up
    return p if p and os.path.isfile(p) else None


CLIP_LOCKS = {}
BIG_VOICE = threading.Lock()  # Chatterbox and Parler are big, so only one of them is in memory at a time


def clone_speak(*args):
    with BIG_VOICE:
        parler.stop()
        indicf5.stop()
        return clone.speak(*args)


def parler_speak(*args):
    with BIG_VOICE:
        clone.unload()
        indicf5.stop()
        return parler.speak(*args)


# ---- voice test page (/voice-test): compares voice models, and changes nothing in the projects ----
TEST_DIR = os.path.join(DATA, "voice_test")  # sample clips recorded on that page, with what is said in them
PAN_TEXT = "ਭਹੰਪੀ ਵਿੱਚ ਸਮਾਰਕਾਂ ਦੇ ਭਵਨ ਨਿਰਮਾਣ ਕਲਾ ਦੇ ਵੇਰਵੇ ਗੁੰਝਲਦਾਰ ਅਤੇ ਹੈਰਾਨ ਕਰਨ ਵਾਲੇ ਹਨ, ਜੋ ਮੈਨੂੰ ਖੁਸ਼ ਕਰਦੇ  ਹਨ।"  # from the model card
# the two lines the app suggests for recording, in correct Hindi letters: the automatic change from Roman gets some of their words wrong
SPOKEN = {
    "namaste doston! aaj hum ek nayi kahani banayenge. ye meri awaaz hai, aur main isse apne cartoon ke liye use karunga.":
        "नमस्ते दोस्तों! आज हम एक नई कहानी बनाएंगे। ये मेरी आवाज़ है, और मैं इसे अपने कार्टून के लिए यूज़ करूंगा।",
    "arre yaar, kal raat maine jo dekha na, tum yakeen nahi karoge! sach mein, main to dar hi gaya tha.":
        "अरे यार, कल रात मैंने जो देखा ना, तुम यकीन नहीं करोगे! सच में, मैं तो डर ही गया था।",
}
APP_REF_TEXT = "Namaste doston! Aaj hum ek nayi kahani banayenge. Ye meri awaaz hai, aur main isse apne cartoon ke liye use karunga."


def ref_texts():
    try:
        with open(os.path.join(TEST_DIR, "texts.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_ref_text(rid, **kw):
    os.makedirs(TEST_DIR, exist_ok=True)
    t = ref_texts()
    t[rid] = {**t.get(rid, {}), **kw}
    p = os.path.join(TEST_DIR, "texts.json")
    with open(p + ".part", "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=1)
    os.replace(p + ".part", p)


def test_refs():
    """Sample clips IndicF5 can copy: the model's own example, voices from the Audio tab, and clips from the test page."""
    t = ref_texts()
    out = [{"id": "sample", "name": "Example voice of the model (a woman)", "text": PAN_TEXT, "fixed": True, "url": None}]
    for v in db.custom_voices():
        k = "cv_" + v["id"]
        out.append({"id": k, "name": "My voice: " + v["name"], "text": in_hindi(t.get(k, {}).get("text", APP_REF_TEXT)), "sure": k in t,
                    "seconds": v["seconds"], "url": f"/files/custom/{v['id']}.wav"})
    for k, x in t.items():
        p = os.path.join(TEST_DIR, k + ".wav")
        if k.startswith("vt_") and os.path.isfile(p):
            out.append({"id": k, "name": x.get("name") or "Test clip", "text": in_hindi(x.get("text", "")), "sure": bool(x.get("text")),
                        "seconds": round(audio.wav_seconds(p), 1), "url": f"/files/voicetest/{k}.wav"})
    return out


def in_hindi(text):
    """What is said in a sample clip, in Hindi letters."""
    text = " ".join(str(text).split())
    return SPOKEN.get(text.lower()) or indicf5.to_devanagari(text)


def ref_wav(rid):
    if rid == "sample":
        dst, src = os.path.join(TEST_DIR, "sample.wav"), indicf5.sample_clip()
        if src and not os.path.isfile(dst):
            os.makedirs(TEST_DIR, exist_ok=True)
            audio.run_ffmpeg(["-i", src, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", dst])
        return dst
    if re.match(r"^cv_[A-Za-z0-9]+$", rid):
        return os.path.join(DIRS["voices_custom"], rid[3:] + ".wav")
    return os.path.join(TEST_DIR, rid + ".wav") if re.match(r"^vt_[a-z0-9]+$", rid) else ""


def test_f5(text, rid, ref_text, how=""):
    if not indicf5.available() and not os.environ.get("PUPPET_FAKE_VOICE"):
        raise ValueError("IndicF5 is not set up yet.")
    rid, ref_text = f5_split(f"f5:{rid}|{ref_text}")
    if rid != "sample" and ref_text:
        save_ref_text(rid, text=ref_text)
    return toned(f5_make(text, rid, ref_text, speed_of(how)), text, parler.with_how("f5:", how))


# ---- IndicF5, for the test page and for characters. A voice is "f5:<sample clip>|<what is said in it>" ----
def f5_split(voice):
    rid, _, words = voice[3:].partition("|")
    return rid, PAN_TEXT if rid == "sample" else in_hindi(words[:600])


def f5_path(text, rid, ref_text, speed=1.0):
    new = hinglish.respelt(text)
    key = hashlib.sha1((f"2\n{rid}\n{ref_text}\n{text}" + (f"\n{speed}" if speed != 1 else "") + (f"\n{new}" if new else "")).encode("utf-8")).hexdigest()[:16]
    return os.path.join(DIRS["work"], f"f5_{key}.wav")


def f5_spare(voice):
    """The Piper voice that speaks when IndicF5 can't. The model's own example is a woman."""
    return "hi_IN-priyamvada-medium" if f5_split(voice)[0] == "sample" else "hi_IN-rohan-medium"


def f5_check(rid, ref_text):
    """The sample clip's file. Stops with the reason when the clip or its words can't be used, before any model is loaded."""
    if not ref_text:
        raise ValueError("Write what is said in the sample clip first.")
    ref = ref_wav(rid)
    if not os.path.isfile(ref):
        raise ValueError("The sample clip is missing. Pick another one.")
    if audio.wav_seconds(ref) > 16:
        raise ValueError("The sample clip is too long for IndicF5. Record one of 5 to 12 seconds.")
    from studio import voice_clip
    voice_clip.check_words(ref, ref_text)
    return ref


WORDS_FIT = {}  # (sample clip, its file time, words): whether they fit, because this is asked for every line


def words_fit(ref, words):
    """False when there are no words, or when they can't be what is said in the clip. Other problems with the clip are left to f5_check."""
    k = (ref, os.path.getmtime(ref), words)
    if k not in WORDS_FIT:
        from studio import voice_clip
        try:
            if words:
                voice_clip.check_words(ref, words)
            WORDS_FIT[k] = bool(words)
        except voice_clip.WrongWords:
            WORDS_FIT[k] = False
        except Exception:
            WORDS_FIT[k] = True
    return WORDS_FIT[k]


def spoken_as(text, voice):
    """(the voice that really speaks this line, what the page should say about it). IndicF5 can't copy one of the user's own voices when the
    words written for it are missing or wrong, but Chatterbox needs no words, so it speaks the line in the same voice. Every place that makes
    or looks for a clip asks this first, so that they all mean the same clip. Loads no model."""
    base, how = parler.split_how(voice)
    if not base.startswith("f5:cv_"):
        return voice, ""
    rid, words = f5_split(base)
    cv, ref = db.custom_voice(rid[3:]), ref_wav(rid)
    if not cv or not os.path.isfile(ref) or words_fit(ref, words) or os.path.isfile(clip_path(text, voice)):
        return voice, ""
    if not clone.available() and not os.environ.get("PUPPET_FAKE_VOICE"):
        return voice, ""
    why = f'The words written for "{cv["name"]}" do not match its recording' if words else f'No words are written for the recording of "{cv["name"]}"'
    return parler.with_how("clone:" + cv["id"], how), f'{why}, so IndicF5 could not copy it and My voice: {cv["name"]} was used instead.'


def f5_make(text, rid, ref_text, speed=1.0):
    """Returns the clip's path. A line that comes out bad stops with the reason, and no other voice steps in."""
    out = f5_path(text, rid, ref_text, speed)
    if os.path.isfile(out):
        return out
    ref = f5_check(rid, ref_text)
    if os.environ.get("PUPPET_FAKE_VOICE"):
        audio.run_ffmpeg(["-f", "lavfi", "-i", "sine=frequency=300:duration=1", "-ar", "24000", out])
        return out
    with BIG_VOICE:
        clone.unload()
        parler.stop()
        indicf5.speak(text, ref, ref_text, out, speed)
    return out


def line_group(line):
    """voice_group of the voice that really speaks this line of a video."""
    return voice_group(spoken_as(str(line.get("speak") or "").strip() or str(line.get("text", "")).strip(), str(line.get("voice") or ""))[0])


def voice_group(voice):
    """Lines sorted by this keep each big voice loaded, instead of loading it again for every line."""
    return 3 if voice.startswith("f5:") else 2 if voice.startswith("parler:") else 1 if voice.startswith(("natural:", "clone:")) else 0


CLIP_LOCKS_LOCK = threading.Lock()


def tts_file(text, voice):
    """Like make_clip, but if the same line is already being made, wait for it instead of making it twice."""
    voice, swap = spoken_as(text, voice)
    with CLIP_LOCKS_LOCK:
        lock = CLIP_LOCKS.setdefault(clip_path(text, voice), threading.Lock())
    with lock:
        path, secs, note = make_clip(text, voice)
        out = toned(path, text, voice)
    if out != path:
        path, secs = out, audio.wav_seconds(out)
    return path, secs, " ".join(x for x in (note or swap, how_note(*parler.split_how(voice))) if x)


def make_clip(text, voice):
    """Returns (wav path, seconds, note). A custom voice falls back to Piper if it can't run."""
    note = ""
    voice, how = parler.split_how(voice)
    full = parler.with_how  # the voice together with how this line is spoken
    if voice.startswith("f5:"):
        if indicf5.available() or os.environ.get("PUPPET_FAKE_VOICE") or os.path.isfile(clip_path(text, full(voice, how))):
            out = f5_make(text, *f5_split(voice), speed_of(how))
            secs = audio.wav_seconds(out)
            db.add_clip(os.path.basename(out)[3:-4], full(voice, how), text, os.path.basename(out), secs)
            return out, secs, ""
        voice, note = f5_spare(voice), "IndicF5 is not set up on this computer, so a normal voice was used."
    if voice.startswith("parler:"):
        voice, out = parler.clean(voice), clip_path(text, full(voice, how))
        if os.path.isfile(out):
            return out, audio.wav_seconds(out), ""
        if os.environ.get("PUPPET_FAKE_VOICE"):
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=600:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        if not parler.available():
            text, voice, note = parler.spare_text(text, voice), parler.spare(voice), "The Parler voices need the one-time setup in the Audio tab, so a normal voice was used."
        else:
            try:
                secs = parler_speak(text, full(voice, how), out)
                db.add_clip(os.path.basename(out)[7:-4], full(voice, how), text, os.path.basename(out), secs)
                return out, audio.wav_seconds(out), ""
            except Exception as e:
                text, voice, note = parler.spare_text(text, voice), parler.spare(voice), f"The Parler voice failed ({str(e)[:120]}), so a normal voice was used."
    if voice.startswith("edge:"):  # Microsoft's online voices, for testing only
        out = clip_path(text, full(voice, how))
        if os.path.isfile(out):
            return out, audio.wav_seconds(out), ""
        if os.environ.get("PUPPET_FAKE_VOICE"):
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=720:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        if not edge.available():
            voice, note = edge.spare(voice), "The Microsoft Edge voices need the edge-tts package (see MOVES-GUIDE.md, section 13), so a normal voice was used."
        else:
            try:
                secs = edge.speak(text, voice, out)
                db.add_clip(os.path.basename(out)[5:-4], voice, text, os.path.basename(out), secs)
                return out, secs, ""
            except Exception as e:
                voice, note = edge.spare(voice), f"The Microsoft Edge voice failed ({str(e)[:120]}), so a normal voice was used."
    if voice.startswith("sarvam:"):  # Sarvam's online voices, paid for with the user's own key
        out = clip_path(text, full(voice, how))
        if os.path.isfile(out):
            return out, audio.wav_seconds(out), ""
        if not sarvam.available():
            voice, note = sarvam.spare(voice), sarvam.NO_KEY
        elif os.environ.get("PUPPET_FAKE_VOICE"):
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=780:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        else:
            try:
                secs = sarvam.speak(text, voice, out)
                db.add_clip(os.path.basename(out)[7:-4], voice, text, os.path.basename(out), secs)
                return out, secs, ""
            except Exception as e:
                voice, note = sarvam.spare(voice), f"The Sarvam voice failed ({str(e)[:130]}), so a normal voice was used."
    if voice.startswith("eleven:"):  # ElevenLabs' online voices, paid for with the user's own key
        out = clip_path(text, full(voice, how))
        if os.path.isfile(out):
            return out, audio.wav_seconds(out), ""
        if not eleven.available():
            voice, note = eleven.spare(voice), eleven.NO_KEY
        elif os.environ.get("PUPPET_FAKE_VOICE"):
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=840:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        else:
            try:
                secs = eleven.speak(text, voice, out, eleven_settings(voice, how))
                db.add_clip(os.path.basename(out)[7:-4], full(voice, how), text, os.path.basename(out), secs)
                return out, secs, ""
            except Exception as e:
                voice, note = eleven.spare(voice), f"The ElevenLabs voice failed ({str(e)[:150]}), so a normal voice was used."
    if voice.startswith("natural:"):
        out = clip_path(text, full(voice, how))
        key = os.path.basename(out)[4:-4]
        if os.environ.get("PUPPET_FAKE_VOICE"):
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=520:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        if not clone.available():
            voice, note = "hi_IN-rohan-medium", "The natural voice needs the one-time setup in the Audio tab, so a normal voice was used."
        else:
            try:
                if not os.path.isfile(out):
                    secs = clone_speak(text, None, out, "hi", *acting(voice, how))
                    db.add_clip(key, full(voice, how), text, os.path.basename(out), secs)
                return out, audio.wav_seconds(out), ""
            except Exception as e:
                voice, note = "hi_IN-rohan-medium", f"The natural voice failed ({str(e)[:80]}), so a normal voice was used."
    if voice.startswith("clone:"):
        cv = db.custom_voice(voice[6:])
        lang = (cv or {}).get("language") or "hi"
        fallback = "hi_IN-rohan-medium" if lang == "hi" else "en_US-lessac-medium"
        if not cv:
            voice, note = fallback, "That custom voice was deleted, so a normal voice was used."
        elif os.environ.get("PUPPET_FAKE_VOICE"):
            out = clip_path(text, full(voice, how))
            key = os.path.basename(out)[6:-4]
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=660:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        elif not clone.available():
            voice, note = fallback, "Custom voices need the extra setup (see README), so a normal voice was used."
        else:
            out = clip_path(text, full(voice, how))
            key = os.path.basename(out)[6:-4]
            if not os.path.isfile(out):
                try:
                    secs = clone_line(text, cv, out, lang, acting(voice, how), balance_of(cv["id"]))
                    db.add_clip(key, full(voice, how), text, os.path.basename(out), secs)
                except Exception as e:
                    voice, note = fallback, f"The custom voice failed ({str(e)[:80]}), so a normal voice was used."
            if not note:
                return out, audio.wav_seconds(out), ""
    out = clip_path(text, full(voice, how))
    key = os.path.basename(out)[4:-4]
    if not os.path.isfile(out):
        secs = audio.speak(text, voice, out, DIRS["voices"], speed_of(how))
        db.add_clip(key, full(voice, how), text, os.path.basename(out), secs)
    return out, audio.wav_seconds(out), note


def render(body):
    """Make voices for every line, add sounds, mix, and merge with the recorded video."""
    script = body.get("script") or {}
    total = float(script.get("duration") or 1)
    name = safe_name(body.get("name") or "video", "video").replace(" ", "_")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    notes, clips, f5_bad = [], [], {}
    ready = {}
    for line in sorted(script.get("dialogue", []), key=line_group):
        text = str(line.get("speak") or "").strip() or str(line.get("text", "")).strip()
        if str(line.get("text", "")).strip():
            voice = line.get("voice") or "hi_IN-rohan-medium"
            ready.setdefault((text, voice), None)
            try:
                ready[text, voice] = ready[text, voice] or tts_file(text, voice)
            except Exception as e:
                if not voice.startswith("f5:"):
                    raise
                path, secs, _ = tts_file(text, parler.with_how(f5_spare(voice), parler.split_how(voice)[1]))  # one bad line does not stop the whole video
                ready[text, voice] = path, secs, ""
                f5_bad.setdefault(str(e)[:250].rstrip("."), []).append(str(line["text"]).strip()[:40])
    for why, bad in f5_bad.items():
        more = f" and {len(bad) - 1} more" if len(bad) > 1 else ""
        notes.append(f'IndicF5 failed for "{bad[0]}"{more}, so a normal voice was used. {why}.')
    for line in script.get("dialogue", []):
        text = str(line.get("text", "")).strip()
        if not text:
            continue
        path, secs, note = ready[str(line.get("speak") or "").strip() or text, line.get("voice") or "hi_IN-rohan-medium"]
        if note and note not in notes:
            notes.append(note)
        if secs > float(line["end"]) - float(line["start"]) + 0.3:
            notes.append(f'"{text[:40]}" takes {secs:.1f}s, longer than its bubble')
        clips.append((path, float(line["start"]), float(line.get("volume", 1))))
    if any(str(line.get("voice") or "").startswith("edge:") for line in script.get("dialogue", [])):
        notes.append(edge.WARNING)
    for s in script.get("sounds", []):
        p = sound_path(s.get("file", ""))
        if not p:
            notes.append(f'Sound "{s.get("file")}" was not found, so it was skipped')
            continue
        clips.append((p, float(s["start"]), float(s.get("volume", 1))))
    wav = os.path.join(DIRS["renders"], f"{name}-{stamp}.wav")
    audio.mix(clips, total, wav)
    out = {"audio": "/files/renders/" + os.path.basename(wav), "clips": len(clips), "notes": notes}
    vid = body.get("video")
    if vid:
        if not SAFE_FILE.match(vid):
            raise ValueError("bad video id")
        src = os.path.join(DIRS["work"], vid)
        if not os.path.isfile(src):
            raise ValueError("The recorded video was not found. Record it again.")
        mp4 = os.path.join(DIRS["renders"], f"{name}-{stamp}.mp4")
        audio.merge(src, wav, mp4)
        out["video"] = "/files/renders/" + os.path.basename(mp4)
    db.add_render(body.get("project"), body.get("name"), out.get("video"), out["audio"], total, len(clips), notes)
    return out


IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
MODEL_EXT = (".glb", ".gltf", ".vrm")
MODEL_MAX = 200 * 1024 * 1024


def check_model(data, ext):
    """Stops with the reason when this can't be a 3D model the app reads."""
    if ext not in MODEL_EXT:
        raise ValueError("Use a GLB, glTF or VRM file. An FBX, OBJ or BLEND file has to be exported as GLB first, for example in Blender.")
    if len(data) > MODEL_MAX:
        raise ValueError("This 3D model is too big (over 200 MB).")
    if ext == ".gltf":
        try:
            ok = isinstance(json.loads(data.decode("utf-8-sig")).get("asset"), dict)
        except (ValueError, AttributeError):
            ok = False
    else:
        ok = data[:4] == b"glTF" and int.from_bytes(data[4:8], "little") == 2
    if not ok:
        raise ValueError("This is not a glTF 2.0 model. Export it again as GLB.")


# ---- recorded motions (webcam motion capture), for every 3D character and project ----
def clean_motion(d):
    """Only the fields and numbers a motion has. Nothing else gets into the file."""
    frames = d.get("frames") if isinstance(d, dict) else None
    if not isinstance(frames, list) or not 2 <= len(frames) <= 30 * 180:
        raise ValueError("A motion needs 2 to 5400 frames.")
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e6
    if not all(isinstance(f, list) and len(f) == 38 and all(map(num, f)) for f in frames):
        raise ValueError("The frames of this motion can't be read.")
    name = re.sub(r"\s+", " ", re.sub(r"[^\w\u0300-\u036f\u0900-\u0dff -]+", " ", str(d.get("name") or ""))).strip().lower()[:30].strip()
    if not name:
        raise ValueError("Give the motion a name.")
    fps = 30
    return {"puppet_studio_motion": 1, "name": name, "fps": fps, "dur": round((len(frames) - 1) / fps, 2), "created": time.time(),
            "path": [round(f[37] / 10) for f in frames[::3]] + [round(frames[-1][37] / 10)], "frames": [[int(x) for x in f] for f in frames]}


def save_motion(mid, d):
    d = clean_motion(d)
    p = os.path.join(DIRS["motions"], mid + ".json")
    with open(p + ".part", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(p + ".part", p)
    return {"id": mid, **{k: v for k, v in d.items() if k != "frames"}}


def list_motions():
    out = []
    for n in os.listdir(DIRS["motions"]):
        if n.endswith(".json") and SAFE_ID.match(n[:-5]):
            try:
                with open(os.path.join(DIRS["motions"], n), encoding="utf-8") as f:
                    d = json.load(f)
                out.append({"id": n[:-5], **{k: d[k] for k in ("name", "fps", "dur", "created", "path")}})
            except (OSError, ValueError, KeyError, TypeError):
                pass
    return sorted(out, key=lambda x: x["created"])


def import_zip(data, need_manifest=False, models=False):
    """Copy every picture in a zip into the uploads folder.

    Nothing is unpacked by its own path: each picture gets a new random file name,
    and only its folder and file name inside the zip are sent back, so the page can
    group pictures into characters (one folder per character).

    3D models and motions are taken too when the page asks for them (models), or when the
    manifest in the zip says "mode": "3d".
    """
    if not data:
        raise ValueError("The zip file is empty.")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("This is not a zip file.")
    out, packs, total, manifest, found_models, motions = [], [], 0, None, [], []
    with zf:
        if need_manifest:  # checked before any picture is saved
            found = [i for i in zf.infolist() if i.filename.replace("\\", "/").split("/")[-1].lower() == "manifest.json"
                     and "__MACOSX" not in i.filename]
            if not found:
                raise ValueError("There is no manifest.json in this zip.")
            top = min(found, key=lambda i: i.filename.count("/"))
            if top.file_size > 2 * 1024 * 1024:
                raise ValueError("manifest.json is too big (over 2 MB).")
            try:
                manifest = {"path": top.filename.replace("\\", "/"), "json": json.loads(zf.read(top).decode("utf-8-sig"))}
            except ValueError as e:
                raise ValueError(f"manifest.json is not valid JSON: {e}")
            models = models or isinstance(manifest["json"], dict) and manifest["json"].get("mode") == "3d"
        for info in zf.infolist():
            name = info.filename.replace("\\", "/")
            parts = [x for x in name.split("/") if x]
            if info.is_dir() or not parts or "__MACOSX" in parts or any(x.startswith(".") for x in parts):
                continue
            ext = os.path.splitext(parts[-1])[1].lower()
            if models and ext == ".json" and "motions" in parts[:-1]:
                if info.file_size <= 8 * 1024 * 1024 and len(motions) < 100:
                    try:
                        motions.append(clean_motion(json.loads(zf.read(info).decode("utf-8"))))
                    except ValueError:
                        pass
                continue
            if models and ext in MODEL_EXT:
                total += info.file_size
                if info.file_size > MODEL_MAX or total > 600 * 1024 * 1024 or len(found_models) >= 60:
                    raise ValueError("The 3D models in this zip are too big (up to 200 MB each, 600 MB together).")
                raw = zf.read(info)
                check_model(raw, ext)
                fid = uuid.uuid4().hex[:12] + ext
                with open(os.path.join(DIRS["uploads"], fid), "wb") as f:
                    f.write(raw)
                found_models.append({"path": "/".join(parts)[:300], "id": fid, "url": "/files/uploads/" + fid})
                continue
            if ext == ".json" and info.file_size <= 64 * 1024:
                try:
                    packs.append({"path": "/".join(parts)[:300], "json": json.loads(zf.read(info).decode("utf-8"))})
                except (ValueError, UnicodeDecodeError):
                    pass
                continue
            if ext not in IMAGE_EXT:
                continue
            if len(out) >= 800:
                raise ValueError("The zip has more than 800 pictures. Split it into smaller zips.")
            if info.file_size > 30 * 1024 * 1024:
                continue
            total += info.file_size
            if total > 600 * 1024 * 1024:
                raise ValueError("The pictures in this zip are too big (over 600 MB).")
            with zf.open(info) as src:
                raw = src.read(30 * 1024 * 1024 + 1)
            if len(raw) > 30 * 1024 * 1024:
                continue
            fid = uuid.uuid4().hex[:12] + (".jpg" if ext == ".jpeg" else ext)
            with open(os.path.join(DIRS["uploads"], fid), "wb") as f:
                f.write(raw)
            out.append({"path": "/".join(parts)[:300], "id": fid, "url": "/files/uploads/" + fid})
    if models and not found_models and not manifest:
        raise ValueError("No 3D model (GLB, glTF or VRM) was found in this zip.")
    if not out and not manifest and not models:
        raise ValueError("No pictures (PNG, JPG, WEBP or GIF) were found in this zip.")
    return {"files": out, "packs": packs[:200], "manifest": manifest, "models": found_models, "motions": motions}


def manifest_zip(req):
    """A zip with manifest.json and the pictures it uses. Pictures come only from the uploads folder."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(req.get("manifest"), ensure_ascii=False, indent=2))
        for f in (req.get("files") or [])[:800]:
            src = os.path.join(DIRS["uploads"], os.path.basename(str(f.get("id") or "")))
            name = "images/" + os.path.basename(str(f.get("path") or ""))
            if f.get("model"):  # a 3D character has a folder of its own, like the characters made of pictures
                folder = safe_name(f["model"], "character")
                name = f"{folder}/{folder}{os.path.splitext(src)[1].lower()}"
                if isinstance(f.get("pack"), dict):
                    zf.writestr(f"{folder}/{folder}.json", json.dumps(f["pack"], ensure_ascii=False, indent=2))
            if not os.path.isfile(src):
                raise ValueError(f"The picture {name} is missing from the uploads folder.")
            zf.write(src, name)
        for mid in (req.get("motions") or [])[:100]:
            src = os.path.join(DIRS["motions"], str(mid) + ".json")
            if SAFE_ID.match(str(mid)) and os.path.isfile(src):
                zf.write(src, f"motions/{mid}.json")
    return buf.getvalue()


class Handler(BaseHTTPRequestHandler):
    server_version = "PuppetStudio/1"

    def log_message(self, fmt, *args):
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("  " + (fmt % args) + "\n")

    # ---- helpers ----
    def send_json(self, obj, code=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def fail(self, msg, code=400):
        self.send_json({"error": str(msg)}, code)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1024 * 1024 * 1024:
            raise ValueError("file too large")
        return self.rfile.read(n) if n else b""

    def json_body(self):
        return json.loads(self.body() or b"{}")

    def local_only(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            self.fail("Puppet Studio only answers on this computer", 403)
            return False
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).hostname not in ("127.0.0.1", "localhost"):
            self.fail("Requests from other sites are refused", 403)
            return False
        return True

    def send_file(self, path):
        if not os.path.isfile(path):
            return self.fail("not found", 404)
        size = os.path.getsize(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
        if m and size:
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2) or 0))
            end = min(end, size - 1)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1 if size else 0))
        if path.endswith(".html") or os.path.dirname(path) == os.path.join(WEB, "3d"):
            self.send_header("Cache-Control", "no-store")
        try:
            self.end_headers()
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            # the browser stopped reading, as it does when a video is skipped or closed. Nothing is wrong with the file
            self.close_connection = True

    # ---- routes ----
    def do_GET(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        p = unquote(u.path)
        if p in ("/", "/index.html"):
            return self.send_file(os.path.join(WEB, "index.html"))
        if p in ("/voice-balance", "/voice-balance/"):
            return self.send_file(os.path.join(WEB, "voice-balance.html"))
        if p == "/api/balance":
            return self.send_json({"ready": clone.available() or bool(os.environ.get("PUPPET_FAKE_VOICE")), "device": clone.device() if clone.available() else None,
                                   "voices": [{**v, "settings": balance_of(v["id"])} for v in db.custom_voices()]})
        if p in ("/voice-test", "/voice-test/"):
            return self.send_file(os.path.join(WEB, "voice-test.html"))
        m = re.match(r"^/(3d|models|vendor)/((?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+\.(?:js|mjs|wasm|task|glb))$", p)  # the files of the 3D screen
        if m and ".." not in m.group(2):
            return self.send_file(os.path.join(WEB, m.group(1), *m.group(2).split("/")))
        if p == "/api/motions":
            return self.send_json(list_motions())
        m = re.match(r"^/files/motions/([A-Za-z0-9_-]{1,64})\.json$", p)
        if m:
            return self.send_file(os.path.join(DIRS["motions"], m.group(1) + ".json"))
        if p == "/api/voice_test":
            return self.send_json({"parler": parler.status(), "edge": edge.status(), "sarvam": sarvam.status(), "eleven": eleven.status(), "natural": clone.available(), "mine": db.custom_voices(), "indicf5": indicf5.setup_state(), "refs": test_refs()})
        if p == "/api/setup_indicf5":
            return self.send_json(indicf5.setup_state())
        m = re.match(r"^/files/voicetest/(vt_[a-z0-9]+)\.wav$", p)
        if m:
            return self.send_file(os.path.join(TEST_DIR, m.group(1) + ".wav"))
        if p == "/api/ping":
            return self.send_json({"ok": True, "piper": audio.piper_ok(), "ffmpeg": bool(audio.ffmpeg_path()),
                                   "voices": audio.installed_voices(DIRS["voices"])})
        if p == "/api/look25":  # how far the "Make 2.5D copy" button is
            return self.send_json(look25.state(parse_qs(u.query).get("id", [""])[0]))
        if p == "/api/projects":
            return self.send_json(db.list_projects())
        if p == "/api/library":
            return self.send_json(db.library())
        if p == "/api/renders":
            q = parse_qs(u.query)
            return self.send_json(db.renders((q.get("project") or [None])[0]))
        if p == "/api/setup_voices":
            st = dict(clone.SETUP)
            st["log"] = st["log"][-12:]
            st["ready"] = clone.available()
            return self.send_json(st)
        if p == "/api/setup_parler":
            return self.send_json(parler.setup_state())
        if p == "/api/custom_voices":
            return self.send_json({"parler": parler.status(), "edge": edge.status(), "sarvam": sarvam.status(), "eleven": eleven.status(), "f5": {"ready": indicf5.available(), "supported": indicf5.supported(), "refs": test_refs()}, "voices": db.custom_voices(), "ready": clone.available(), "device": clone.device() if clone.available() else None})
        m = re.match(r"^/files/custom/([A-Za-z0-9]+)\.wav$", p)
        if m:
            return self.send_file(os.path.join(DIRS["voices_custom"], m.group(1) + ".wav"))
        if p == "/api/sounds":
            return self.send_json(list_sounds())
        if p == "/api/voices":
            return self.send_json({"installed": audio.installed_voices(DIRS["voices"]), "catalog": audio.voice_catalog()})
        m = re.match(r"^/files/(uploads|renders|work)/([^/]+)$", p)
        if m and SAFE_FILE.match(m.group(2)):
            return self.send_file(os.path.join(DIRS[m.group(1)], m.group(2)))
        m = re.match(r"^/files/sounds/([^/]+)$", p)
        if m:
            sp = sound_path(m.group(1))
            return self.send_file(sp) if sp else self.fail("not found", 404)
        self.fail("not found", 404)

    def do_PUT(self):
        if not self.local_only():
            return
        lm = re.match(r"^/api/library/([^/]+)$", urlparse(self.path).path)
        if lm:
            if not SAFE_ID.match(lm.group(1)):
                return self.fail("bad character id")
            try:
                ch = self.json_body()
            except Exception:
                return self.fail("bad json")
            if not isinstance(ch, dict):
                return self.fail("bad character")
            ch["id"] = lm.group(1)
            db.save_library(ch)
            update_guide()
            return self.send_json({"ok": True})
        mm = re.match(r"^/api/motions/([A-Za-z0-9_-]{1,64})$", urlparse(self.path).path)
        if mm:
            try:
                return self.send_json(save_motion(mm.group(1), self.json_body()))
            except ValueError as e:
                return self.fail(e)
        m = re.match(r"^/api/projects/([^/]+)$", urlparse(self.path).path)
        if not m or not SAFE_ID.match(m.group(1)):
            return self.fail("bad project id")
        try:
            data = self.json_body()
        except Exception:
            return self.fail("bad json")
        if not isinstance(data, dict):
            return self.fail("bad project")
        dialogue = data.pop("_dialogue", None)
        data["id"] = m.group(1)
        db.save_project(data, dialogue if isinstance(dialogue, list) else None)
        self.send_json({"ok": True})

    def do_DELETE(self):
        if not self.local_only():
            return
        p = urlparse(self.path).path
        m = re.match(r"^/api/projects/([^/]+)$", p)
        if m and SAFE_ID.match(m.group(1)):
            db.delete_project(m.group(1))
            return self.send_json({"ok": True})
        m = re.match(r"^/api/motions/([A-Za-z0-9_-]{1,64})$", p)
        if m:
            f = os.path.join(DIRS["motions"], m.group(1) + ".json")
            if os.path.isfile(f):
                os.remove(f)
            return self.send_json({"ok": True})
        m = re.match(r"^/api/library/([^/]+)$", p)
        if m and SAFE_ID.match(m.group(1)):
            db.delete_library(m.group(1))
            return self.send_json({"ok": True})
        m = re.match(r"^/api/custom_voices/([A-Za-z0-9]+)$", p)
        if m:
            cv = db.custom_voice(m.group(1))
            if cv:
                f = os.path.join(DIRS["voices_custom"], cv["file"])
                if os.path.isfile(f):
                    os.remove(f)
                if os.path.isfile(balance_file(cv["id"])):
                    os.remove(balance_file(cv["id"]))
                db.remove_custom_voice(cv["id"])
            return self.send_json({"ok": True})
        m = re.match(r"^/api/(uploads|sounds)/([^/]+)$", p)
        if m:
            name = unquote(m.group(2))
            f = os.path.join(DIRS[m.group(1)], name)
            if SAFE_FILE.match(name) and os.path.isfile(f):
                os.remove(f)
            if m.group(1) == "sounds":
                db.remove_sound(name)
            return self.send_json({"ok": True})
        self.fail("not found", 404)

    def do_POST(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/api/upload":
                kind = q.get("kind", "image")
                data = self.body()
                if not data:
                    return self.fail("empty file")
                if kind == "sound":
                    name = safe_name(q.get("name"), "sound.wav")
                    with open(os.path.join(DIRS["sounds"], name), "wb") as f:
                        f.write(data)
                    db.add_sound(name, name)
                    return self.send_json({"id": name, "url": "/files/sounds/" + name, "name": name})
                ext = os.path.splitext(safe_name(q.get("name"), "image.png"))[1].lower()
                if kind == "model":
                    check_model(data, ext)
                    fid = uuid.uuid4().hex[:12] + ext
                    with open(os.path.join(DIRS["uploads"], fid), "wb") as f:
                        f.write(data)
                    return self.send_json({"id": fid, "url": "/files/uploads/" + fid})
                if ext not in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"):
                    ext = ".png"
                fid = uuid.uuid4().hex[:12] + ext
                with open(os.path.join(DIRS["uploads"], fid), "wb") as f:
                    f.write(data)
                return self.send_json({"id": fid, "url": "/files/uploads/" + fid})
            if u.path == "/api/setup_voices":
                if clone.available():
                    return self.send_json({"ready": True, "done": True, "ok": True, "running": False, "step": "Already set up", "log": []})
                if os.environ.get("PUPPET_FAKE_VOICE"):
                    return self.send_json({"ready": False, "running": False, "done": True, "ok": False, "step": "Test mode: setup not run", "log": ["test mode"]})
                st = dict(clone.start_setup())
                st["log"] = st["log"][-12:]
                return self.send_json(st)
            if u.path == "/api/sarvam_key":  # kept in .env. The answer says only whether there is a key
                sarvam.save_key(self.json_body().get("key"))
                return self.send_json({"ready": sarvam.available()})
            if u.path == "/api/eleven_key":  # kept in .env. A new key is tried before it is saved
                eleven.save_key(self.json_body().get("key"))
                return self.send_json(eleven.status())
            if u.path == "/api/eleven_voices":  # fetch the account's voices again
                eleven.refresh()
                return self.send_json(eleven.status())
            if u.path == "/api/eleven_find":  # search ElevenLabs' public Voice Library
                if not eleven.available():
                    return self.fail("Save your ElevenLabs API key first.")
                return self.send_json({"voices": eleven.find(str(self.json_body().get("search") or "").strip()[:80])})
            if u.path == "/api/eleven_pick":  # put a library voice in the app's lists, or take it out
                b = self.json_body()
                eleven.pick(b.get("voice") or {}, bool(b.get("keep")))
                return self.send_json(eleven.status())
            if u.path == "/api/setup_parler":
                if not parler.available() and not os.environ.get("PUPPET_FAKE_VOICE"):
                    parler.start_setup()
                return self.send_json(parler.setup_state())
            if u.path == "/api/setup_indicf5":
                if not indicf5.available() and not os.environ.get("PUPPET_FAKE_VOICE"):
                    indicf5.start_setup()
                return self.send_json(indicf5.setup_state())
            if u.path == "/api/voice_test/f5":
                b = self.json_body()
                text = str(b.get("text") or "").strip()[:400]
                if not text:
                    return self.fail("Type a sentence first.")
                how = str(b.get("how") or "").strip()[:80]
                path = test_f5(text, str(b.get("ref") or "sample"), str(b.get("ref_text") or "").strip()[:600], how)
                return self.send_json({"how": how, "tone_note": how_note("f5:", how), "url": "/files/work/" + os.path.basename(path), "seconds": round(audio.wav_seconds(path), 2)})
            if u.path == "/api/voice_test/words":
                b = self.json_body()
                rid, words = f5_split(f"f5:{b.get('ref') or ''}|{b.get('text') or ''}")
                problem = ""
                if rid:  # from a character's Edit window: say if the words can't be right, and keep them with the clip if they can
                    try:
                        f5_check(rid, words)
                    except Exception as e:
                        problem = str(e)
                    if rid != "sample" and not problem:
                        save_ref_text(rid, text=words)
                return self.send_json({"text": words, "problem": problem})
            if u.path == "/api/voice_test/ref":
                if q.get("consent") != "1":
                    return self.fail("Please confirm that this is your voice or that you have permission.")
                data = self.body()
                if not data:
                    return self.fail("empty recording")
                os.makedirs(TEST_DIR, exist_ok=True)
                rid = "vt_" + uuid.uuid4().hex[:10]
                raw, dst = os.path.join(TEST_DIR, rid + ".bin"), os.path.join(TEST_DIR, rid + ".wav")
                with open(raw, "wb") as f:
                    f.write(data)
                try:
                    audio.run_ffmpeg(["-i", raw, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", "-af",
                                      "silenceremove=start_periods=1:start_threshold=-45dB,loudnorm", dst])
                finally:
                    os.remove(raw)
                secs = audio.wav_seconds(dst)
                if not 3 <= secs <= 16:
                    os.remove(dst)
                    return self.fail(f"The clip is {secs:.0f} seconds long. Use 5 to 12 seconds of clear speech.")
                save_ref_text(rid, name=(q.get("name") or "").strip()[:40] or time.strftime("Clip %d %b, %H:%M"), text="")
                return self.send_json({"id": rid, "refs": test_refs()})
            if u.path == "/api/parler_describe":  # what the model will be told, in English
                b = self.json_body()
                voice = "parler:" + str(b.get("voice") or "")[:400]
                caption, hint = parler.describe(voice)
                return self.send_json({"caption": caption, "hint": hint, "text": parler.script_text(str(b.get("text") or "")[:600], voice)})
            if u.path == "/api/look25":  # new 2.5D pictures for a character. Its own pictures are not changed
                return self.send_json({"job": look25.start(self.json_body().get("parts"), DIRS["uploads"])})
            if u.path == "/api/import_zip":
                return self.send_json(import_zip(self.body(), q.get("manifest") == "1", q.get("models") == "1"))
            if u.path == "/api/manifest_zip":
                data = manifest_zip(self.json_body())
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if u.path == "/api/clips":  # which of these lines already have a clip on disk
                out = []
                for x in (self.json_body().get("lines") or [])[:5000]:
                    p = saved_clip(str(x.get("text", "")).strip()[:600], str(x.get("voice") or "hi_IN-rohan-medium"))
                    out.append("/files/work/" + os.path.basename(p) if p else None)
                return self.send_json({"urls": out})
            if u.path == "/api/tts":
                b = self.json_body()
                text = str(b.get("text", "")).strip()[:600]
                if not text:
                    return self.fail("nothing to say")
                path, secs, note = tts_file(text, str(b.get("voice") or "hi_IN-rohan-medium"))
                return self.send_json({"url": "/files/work/" + os.path.basename(path), "seconds": round(secs, 2), "note": note})
            if u.path == "/api/balance":  # the voice balance page: clean a recording, hear a line before and after, and keep the settings
                b = self.json_body()
                cv = db.custom_voice(str(b.get("id") or ""))
                if not cv:
                    return self.fail("That voice was not found. Reload the page.")
                s, do = balance.settings(b.get("settings")), b.get("do")
                if do == "save":
                    save_balance(cv["id"], s)
                    return self.send_json({"settings": s})
                if do == "clean":
                    path, info = clean_ref(cv, s)
                    return self.send_json({"url": "/files/work/" + os.path.basename(path), "info": info})
                text = str(b.get("text") or "").strip()[:400]
                if do != "say" or not text:
                    return self.fail("nothing to say")
                how = " ".join(str(b.get("how") or "").replace("|", " ").lower().split())[:80]
                voice = parler.with_how("clone:" + cv["id"], how)
                out = clip_path(text, voice, s)
                with CLIP_LOCKS.setdefault(out, threading.Lock()):
                    if not os.path.isfile(out):
                        secs = clone_line(text, cv, out, cv["language"] or "hi", acting("clone:" + cv["id"], how, s), s)
                        db.add_clip(os.path.basename(out)[6:-4], voice, text, os.path.basename(out), secs)
                    out = toned(out, text, voice, s)
                return self.send_json({"url": "/files/work/" + os.path.basename(out), "seconds": round(audio.wav_seconds(out), 2)})
            if u.path == "/api/custom_voices":
                if q.get("consent") != "1":
                    return self.fail("Please confirm that this is your voice or that you have permission.")
                data = self.body()
                if not data:
                    return self.fail("empty recording")
                vid = uuid.uuid4().hex[:10]
                raw = os.path.join(DIRS["work"], f"ref_{vid}.bin")
                with open(raw, "wb") as f:
                    f.write(data)
                fname = vid + ".wav"
                dst = os.path.join(DIRS["voices_custom"], fname)
                try:
                    # not loudnorm: it turns the noise up in every pause
                    audio.run_ffmpeg(["-i", raw, "-ac", "1", "-ar", "24000", "-af",
                                      "silenceremove=start_periods=1:start_threshold=-55dB", "-t", "20", "-c:a", "pcm_s16le", dst])
                    a, rate = balance.read(dst)
                    balance.write(dst, balance.level(a, rate), rate)
                finally:
                    os.remove(raw)
                secs = audio.wav_seconds(dst)
                if secs < 3:
                    os.remove(dst)
                    return self.fail("The recording is too short. Record 8 to 15 seconds of clear speech.")
                lang = q.get("language", "hi") if q.get("language") in ("hi", "en") else "hi"
                name = (q.get("name") or "My voice").strip()[:40] or "My voice"
                save_balance(vid, balance.settings({"on": True}))
                db.add_custom_voice(vid, name, fname, lang, secs)
                return self.send_json({"id": vid, "name": name, "seconds": round(secs, 1), "language": lang})
            if u.path == "/api/video":
                ext = ".mp4" if "mp4" in (self.headers.get("Content-Type") or "") else ".webm"
                vid = "rec_" + uuid.uuid4().hex[:12] + ext
                with open(os.path.join(DIRS["work"], vid), "wb") as f:
                    f.write(self.body())
                return self.send_json({"id": vid, "url": "/files/work/" + vid})
            if u.path == "/api/render":
                return self.send_json(render(self.json_body()))
        except Exception as e:  # report the problem to the page
            return self.fail(e, 500)
        self.fail("not found", 404)


class Server(ThreadingHTTPServer):
    request_queue_size = 128  # the page asks for many pictures at once. With the usual 5, some were refused and never showed


def main():
    ap = argparse.ArgumentParser(description="Puppet Studio, local version")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    srv = Server(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{a.port}/"
    print("\n  Puppet Studio is running.")
    print(f"  Open {url} in Chrome (it should open by itself).")
    print(f"  Voices: {'ready' if audio.piper_ok() else 'NOT ready: run  pip install -r requirements.txt'}")
    print(f"  ffmpeg: {'ready' if audio.ffmpeg_path() else 'NOT ready: run  pip install -r requirements.txt'}")
    print(f"  Custom voices: {'ready on ' + clone.device() if clone.available() else 'not set up (optional, see README)'}")
    print(f"  Parler voices: {'ready' if parler.available() else 'not set up (optional, see README)'}")
    print(f"  Database: {os.path.join(DATA, 'puppet_studio.db')}")
    if IMPORTED:
        print(f"  Moved {IMPORTED} saved project(s) into the database.")
    update_guide()
    print("  Keep this window open while you work. Press Ctrl+C to stop.\n")
    if audio.piper_ok() and not os.environ.get("PUPPET_FAKE_VOICE"):
        threading.Thread(target=audio.prepare_default_voices, args=(DIRS["voices"],), daemon=True).start()
    if not a.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
    finally:
        parler.kill()
        indicf5.kill()


if __name__ == "__main__":
    main()
