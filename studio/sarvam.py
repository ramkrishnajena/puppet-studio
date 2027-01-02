"""Sarvam AI's Bulbul voices, through Sarvam's own API. Online, and paid for with the user's own API key.

The key is in the .env file next to run.py (SARVAM_API_KEY=...), which git leaves out. The Audio tab writes it there.
It is sent only to Sarvam: never to the page, the database, the notes or the log.
A voice is written "sarvam:shubh". How one line is spoken comes after ||, as with every other voice.
API: https://docs.sarvam.ai/api-reference/text-to-speech/convert
"""
import base64
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request

from .audio import run_ffmpeg, wav_seconds
from .hinglish import to_devanagari

URL = "https://api.sarvam.ai/text-to-speech"
MODEL = "bulbul:v3"
ENV_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
VAR = "SARVAM_API_KEY"
# every speaker of bulbul:v3, all of them speak Hindi. First the four that Sarvam recommends for Hindi
MALE = "shubh ashutosh aditya rahul rohan amit dev ratan varun manan sumit kabir aayan advait anand tarun sunny mani gokul vijay mohit rehan soham".split()
FEMALE = "priya suhani ritu neha pooja simran kavya ishita shreya roopa tanya shruti kavitha rupali".split()
NAMES = {**{n: (n.capitalize(), "male") for n in MALE}, **{n: (n.capitalize(), "female") for n in FEMALE}}
NAMES["varun"] = ("Varun", "male, deep and dramatic")
NO_KEY = "No Sarvam API key is set, so a normal voice was used. Paste your key in the Audio tab, under Sarvam voices."


def _lines():
    try:
        with open(ENV_FILE, encoding="utf-8-sig") as f:  # Notepad may put a mark at the start
            return f.read().splitlines()
    except FileNotFoundError:
        return []


def _line(var):
    return re.compile(r"^\s*(?:export\s+)?" + var + r"\s*=\s*(.*?)\s*$")


def _key(var=VAR):
    for line in _lines():
        m = _line(var).match(line)
        if m and m[1].strip("\"' "):
            return m[1].strip("\"' ")
    return os.environ.get(var, "").strip()


def check_key(key):
    key = str(key or "").strip().strip("\"'")
    if key and not re.fullmatch(r"[\x21-\x7e]{8,300}", key):
        raise ValueError("That does not look like an API key. Copy the whole key from the website, without spaces.")
    return key


def save_key(key, var=VAR):
    """Put the key in the .env file, or take it out when it is empty. Other lines of the file stay. studio/eleven.py keeps its key here too."""
    key = check_key(key)
    keep = [x for x in _lines() if not _line(var).match(x)] + ([f"{var}={key}"] if key else [])
    tmp = ENV_FILE + ".tmp"  # .env.* is left out of git too
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("".join(x + "\n" for x in keep))
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, ENV_FILE)


def available():
    return bool(_key())


def status():
    return {"ready": available(), "names": [[k, *v] for k, v in NAMES.items()]}


def spare(voice):
    """The Piper voice that speaks when this one can't."""
    return "hi_IN-priyamvada-medium" if voice[7:] in FEMALE else "hi_IN-rohan-medium"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # the key must not travel on to another address
        return None


def _opener():
    try:
        import certifi  # Python on a Mac often has no certificates of its own
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    return urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=ctx))


def _why(code, body, key):
    """What went wrong, in short and simple words."""
    if code in (401, 403):
        return "Sarvam refused the API key, check it in the Audio tab"
    if code == 402:
        return "the Sarvam credits are used up, add more on Sarvam's billing page"
    if code == 429:
        return "too many requests to Sarvam, wait a minute and try again"
    try:
        msg = str(json.loads(body)["error"]["message"])
    except (ValueError, KeyError, TypeError):
        msg = ""
    return f"Sarvam error {code}" + (": " + msg.replace(key, "***")[:90] if msg else "")


def _ask(text, name, key):
    data = json.dumps({"text": text, "language_code": "hi-IN", "speaker": name, "model": MODEL,
                       "speech_sample_rate": 24000, "output_audio_codec": "wav"}).encode("utf-8")
    opener = _opener()
    for again in (True, False):  # a busy service is asked twice
        req = urllib.request.Request(URL, data=data, headers={"Content-Type": "application/json", "api-subscription-key": key})
        try:
            with opener.open(req, timeout=60) as r:
                audios = json.loads(r.read()).get("audios")
            if not audios:
                raise RuntimeError("Sarvam sent no voice, try again")
            return base64.b64decode(audios[0])
        except urllib.error.HTTPError as e:
            if not (again and (e.code == 429 or e.code >= 500)):
                raise RuntimeError(_why(e.code, e.read(), key)) from None
        except (OSError, ValueError):  # no internet, or an answer that was cut off
            if not again:
                raise RuntimeError("Sarvam could not be reached, check the internet") from None
        time.sleep(1.5)


def speak(text, voice, out_path):
    """Make one clip. Returns seconds."""
    name, key = voice[7:], _key()
    if name not in NAMES:
        raise ValueError(f'"{name}" is not one of the Sarvam voices in the app')
    text = to_devanagari(text)
    if len(text) > 2500:
        raise ValueError("the line is too long for Sarvam, over 2500 letters")
    raw, tmp = out_path + ".raw", out_path + ".part.wav"
    try:
        with open(raw, "wb") as f:
            f.write(_ask(text, name, key))
        run_ffmpeg(["-i", raw, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", tmp])
        os.replace(tmp, out_path)
    finally:
        for p in (raw, tmp):
            if os.path.isfile(p):
                os.remove(p)
    return wav_seconds(out_path)
