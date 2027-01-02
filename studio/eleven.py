"""ElevenLabs voices, through ElevenLabs' own API. Online, and paid for with the user's own API key.

The key is in the .env file next to run.py (ELEVENLABS_API_KEY=...), which git leaves out. The Audio tab writes it there.
It is sent only to ElevenLabs: never to the page, the database, the notes or the log.
Two models, and every voice speaks with both: "eleven:<voice id>" is Multilingual v2, "eleven:<voice id>@v3" is Eleven v3.
v2 has no words for feelings, so a tone changes its settings and the app changes the clip. v3 reads audio tags like [angry]. How one line is spoken comes after ||, as with every other voice.
Which voices there are depends on the account, so the list is fetched once and kept in data/elevenlabs_voices.json.
The most used Hindi voices of ElevenLabs' public Voice Library, and the ones the user added from it, are in data/elevenlabs_library.json.
They are used by their id, and nothing is added to the user's ElevenLabs account. ElevenLabs refuses them on its free plan.
API: https://elevenlabs.io/docs/api-reference/text-to-speech/convert
"""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from . import sarvam
from .audio import run_ffmpeg, wav_seconds
from .hinglish import to_devanagari

API = "https://api.elevenlabs.io"
MODEL = "eleven_multilingual_v2"  # speaks Hindi
MODEL3 = "eleven_v3"  # speaks Hindi too
VAR = "ELEVENLABS_API_KEY"
VOICES_FILE = os.path.join(os.path.dirname(sarvam.ENV_FILE), "data", "elevenlabs_voices.json")
LIBRARY_FILE = os.path.join(os.path.dirname(VOICES_FILE), "elevenlabs_library.json")
TOP = 50  # how many popular library voices are offered
LOCK = threading.Lock()
VOICE_ID = re.compile(r"[A-Za-z0-9]{10,40}")
NO_KEY = "No ElevenLabs API key is set, so a normal voice was used. Paste your key in the Audio tab, under ElevenLabs voices."
NO_CREDITS = "the ElevenLabs credits (quota) are used up, wait for the monthly reset or add more on ElevenLabs' site"
PAID = "your ElevenLabs plan is free, and the free plan cannot use Voice Library voices in apps: a paid plan is needed"
STRONG = ("angry", "scared", "surprised", "excited", "desperate", "tearful", "urgent")
# Eleven v3: what parler.delivery() understood, and the audio tag for it. The tag is not spoken, but its letters are charged
TAGS = {
    "tone": {"angry": "angry", "very happy and excited": "excited", "happy, cheerful": "happy", "playful, funny": "playful", "surprised": "surprised",
             "sad": "sad", "sad, tearful": "crying", "scared, trembling": "scared", "worried": "worried", "gentle, loving": "lovingly", "calm": "calm",
             "serious, commanding": "serious", "monotone": "monotone", "sarcastic, mocking": "sarcastic", "shy, hesitant": "shyly", "proud, confident": "proudly",
             "tired, weak": "tired", "pleading, desperate": "pleading", "mysterious, suspenseful": "mysterious", "urgent, tense": "urgently",
             "confused": "confused", "curious": "curious", "relieved": "relieved"},
    "volume": {"loud": "shouting", "soft": "softly", "whispering": "whispers"},
    "pace": {"very slowly": "very slowly", "slowly": "slowly", "fast": "rushed", "very fast": "very rushed"},
}
STEADY = ("calm", "serious", "tired", "monotone", "relieved")


def split(voice):
    """"eleven:<id>@v3" -> ("<id>", True if it is Eleven v3)"""
    vid, _, model = voice[7:].partition("@")
    return vid, model == "v3"


def tags(got):
    """The audio tags for Eleven v3: {"tone": "angry", "volume": "loud"} -> '[angry] [shouting]'"""
    return " ".join(f"[{TAGS[k][got[k]]}]" for k in ("tone", "volume", "pace") if got.get(k) in TAGS[k])


def _key():
    return sarvam._key(VAR)


def available():
    return bool(_key())


def voices():
    """The account's voices as they were last fetched: [[id, name, "female, speaks Hindi"], ...]"""
    try:
        with open(VOICES_FILE, encoding="utf-8") as f:
            return [[str(x) for x in v[:3]] for v in json.load(f)]
    except (OSError, ValueError, TypeError):
        return []


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def _library():
    """{"top": popular voices, "mine": voices the user added, "paid_needed": True, False, or None when it is not known yet}"""
    try:
        with open(LIBRARY_FILE, encoding="utf-8") as f:
            d = json.load(f)
        return {"top": list(d.get("top") or []), "mine": list(d.get("mine") or []), "paid_needed": d.get("paid_needed")}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"top": [], "mine": [], "paid_needed": None}


def _change(**new):
    with LOCK:
        d = _library()
        if any(d[k] != v for k, v in new.items()):
            _save(LIBRARY_FILE, {**d, **new})


def library():
    """The library voices that are offered: the user's own picks first, then the popular ones. Not those already in the account."""
    d, seen, out = _library(), {v[0] for v in voices()}, []
    for v in [{**x, "mine": True} for x in d["mine"]] + d["top"]:
        if v["id"] not in seen:
            seen.add(v["id"])
            out.append(v)
    return out


def status():
    return {"ready": available(), "names": voices(), "library": library(), "paid_needed": _library()["paid_needed"]}


def spare(voice):
    """The Piper voice that speaks when this one can't."""
    about = next((v[2] for v in voices() + [[x["id"], x["name"], x["about"]] for x in library()] if v[0] == split(voice)[0]), "")
    return "hi_IN-priyamvada-medium" if about.startswith("female") else "hi_IN-rohan-medium"


def settings(got, speed, voice):
    """What the model is asked for besides the words. Eleven v3 gets tags. Its speed setting hardly does anything, so the pace is a tag too,
    and with stability 0 it follows the tags best."""
    if split(voice)[1]:
        t = tags(got)
        return {"tags": t, "stability": 0.0} if t else {"stability": 0.5}
    return _settings2(got, speed)


def _settings2(got, speed):
    """Multilingual v2 has no words for feelings. Low stability lets the voice act more, style makes it stronger, speed is the pace.
    got is what parler.delivery() understood. Empty for a line without a tone: then the voice's own settings on ElevenLabs are used."""
    feel, out = got.get("tone", ""), {}
    if got.get("volume") == "loud" or any(w in feel for w in STRONG):
        out = {"stability": 0.3, "style": 0.6}
    elif got.get("volume") in ("soft", "whispering") or any(w in feel for w in STEADY):
        out = {"stability": 0.7, "style": 0.0}
    elif feel:
        out = {"stability": 0.4, "style": 0.35}
    if speed != 1:
        out["speed"] = max(0.7, min(1.2, speed))  # the most it accepts
    return out


def _why(status_code, body, key):
    """What went wrong in short and simple words, and whether asking again can help."""
    try:
        d = json.loads(body)["detail"]
        d = d if isinstance(d, dict) else {"message": str(d)}
    except (ValueError, KeyError, TypeError):
        d = {}
    what, msg = f"{d.get('code')} {d.get('status')}", str(d.get("message") or "").replace(key, "***")
    if "paid_plan_required" in what or "library voices" in msg:
        return PAID, False
    if re.search(r"quota|insufficient_credits|daily_generation_limit", what):
        return NO_CREDITS, False
    if "permission" in what:
        return "the ElevenLabs key is not allowed to do this, give it access to Text to Speech and Voices (read) on ElevenLabs' site", False
    if "voice_not_found" in what or status_code == 404:
        return "this voice is no longer in your ElevenLabs account, refresh the list in the Audio tab", False
    if status_code == 401 and ("api_key" in what or not msg):
        return "ElevenLabs refused the API key, check it in the Audio tab", False
    if status_code == 429:
        return "ElevenLabs is busy or got too many requests, wait a minute and try again", True
    return f"ElevenLabs error {status_code}" + (": " + msg[:90] if msg else ""), status_code >= 500


def _ask(path, key, body=None):
    opener = sarvam._opener()
    data = None if body is None else json.dumps(body).encode("utf-8")
    for again in (True, False):  # a busy service is asked twice
        req = urllib.request.Request(API + path, data=data, headers={"Content-Type": "application/json", "xi-api-key": key})
        try:
            with opener.open(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            why, retry = _why(e.code, e.read(), key)
            if not (again and retry):
                raise RuntimeError(why) from None
        except OSError:
            if not again:
                raise RuntimeError("ElevenLabs could not be reached, check the internet") from None
        time.sleep(1.5)


def find(search="", key=None, size=30):
    """Hindi voices of the public Voice Library, the ones that most people saved first."""
    q = urllib.parse.urlencode({"language": "hi", "sort": "cloned_by_count", "page_size": size, **({"search": search} if search else {})})
    out = []
    for v in json.loads(_ask("/v1/shared-voices?" + q, key or _key())).get("voices") or []:
        rate = v.get("rate") or 1
        about = ", ".join(x for x in (str(v.get("gender") or ""), "Voice Library", f"costs {rate:g}x credits" if rate > 1 else "") if x)
        sample = str(v.get("preview_url") or "")
        out.append({"id": v["voice_id"], "name": str(v.get("name") or v["voice_id"]).strip()[:80], "about": about,
                    "saves": int(v.get("cloned_by_count") or 0), "sample": sample if sample.startswith("https://") else ""})
    return out


def pick(v, keep):
    """Put a library voice in the app's voice lists, or take it out. Only in this app: the ElevenLabs account stays as it is."""
    vid = str(v.get("id") or "")
    if not VOICE_ID.fullmatch(vid):
        raise ValueError("That is not an ElevenLabs voice.")
    sample = str(v.get("sample") or "")[:500]
    row = {"id": vid, "name": str(v.get("name") or vid)[:80], "about": str(v.get("about") or "Voice Library")[:80],
           "saves": int(v.get("saves") or 0), "sample": sample if sample.startswith("https://") else ""}
    _change(mine=[x for x in _library()["mine"] if x["id"] != vid] + ([row] if keep else []))


def _plan(key):
    """True if the plan is free, False if it is paid, None if this key is not allowed to look."""
    try:
        tier = json.loads(_ask("/v1/user/subscription", key)).get("tier")
        return tier == "free" if tier else None
    except (RuntimeError, ValueError):
        return None


def refresh(key=None):
    """Fetch the account's voices and the popular library voices, and keep the lists. Account voices that ElevenLabs has checked in Hindi come first."""
    key = key or _key()
    if not key:
        raise ValueError("No ElevenLabs API key is set. Paste your key first.")
    found, page = [], ""
    for _ in range(20):
        d = json.loads(_ask("/v2/voices?page_size=100" + (f"&next_page_token={urllib.parse.quote(page)}" if page else ""), key))
        for v in d.get("voices") or []:
            hindi = any(str(x.get("language", "")).startswith("hi") for x in v.get("verified_languages") or [])
            about = ", ".join(x for x in (str((v.get("labels") or {}).get("gender") or ""), "speaks Hindi" if hindi else "",
                                        "Voice Library" if (v.get("sharing") or {}).get("status") == "copied" else "") if x)  # saved from the library
            found.append([v["voice_id"], str(v.get("name") or v["voice_id"])[:60], about or "voice", hindi])
        page = d.get("next_page_token") or ""
        if not (d.get("has_more") and page):
            break
    names = [v[:3] for v in sorted({v[0]: v for v in found}.values(), key=lambda v: (not v[3], v[1].lower()))]
    _save(VOICES_FILE, names)
    try:
        new = {"top": find("", key, TOP)}
    except (RuntimeError, ValueError):  # the account's own voices still work
        new = {}
    plan = _plan(key)
    if plan is not None or key != _key():  # another key may be on another plan
        new["paid_needed"] = plan
    _change(**new)
    return names


def save_key(key):
    """Keep the key in .env, or take it out when it is empty. A new key is tried first, by fetching the voices with it."""
    key = sarvam.check_key(key)
    if key:
        refresh(key)
    sarvam.save_key(key, VAR)


def speak(text, voice, out_path, how):
    """Make one clip. how is what settings() gave. Returns seconds."""
    vid, v3 = split(voice)
    if not VOICE_ID.fullmatch(vid):
        raise ValueError(f'"{vid[:40]}" is not an ElevenLabs voice id')
    text = to_devanagari(text)
    body = {"text": text, "model_id": MODEL}
    if v3:
        body = {"text": f"{how['tags']} {text}" if how.get("tags") else text, "model_id": MODEL3, "language_code": "hi",
                "voice_settings": {"stability": how.get("stability", 0.5)}}
    elif how:
        body["voice_settings"] = how
    raw, tmp = out_path + ".mp3", out_path + ".part.wav"
    try:
        shared = any(v["id"] == vid for v in library()) or any(v[0] == vid and "Voice Library" in v[2] for v in voices())
        try:
            sound = _ask(f"/v1/text-to-speech/{vid}?output_format=mp3_44100_128", _key(), body)
        except RuntimeError as e:
            if str(e) == PAID:
                _change(paid_needed=True)
            raise
        if shared:
            _change(paid_needed=False)  # it works, for example after an upgrade
        if not sound:
            raise RuntimeError("ElevenLabs sent no voice, try again")
        with open(raw, "wb") as f:
            f.write(sound)
        run_ffmpeg(["-i", raw, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", tmp])
        os.replace(tmp, out_path)
    finally:
        for p in (raw, tmp):
            if os.path.isfile(p):
                os.remove(p)
    return wav_seconds(out_path)
