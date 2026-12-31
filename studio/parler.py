"""Indic Parler-TTS voices (ai4bharat/indic-parler-tts, Apache 2.0): Rohit, Divya, Aman and Rani in Hindi, Manas and Debjani in Odia.

The tools live in their own folder (.venv-parler), because they need other versions than Chatterbox does.
The model runs in a helper program (parler_worker.py) that closes itself when it is not used for a while,
so its memory comes back. Set it up with setup_parler.py, or the button in the Audio tab.

A voice is written "parler:Divya" or "parler:Divya|buzurg aurat, dheere bolti hai". How one line is spoken comes after ||,
like "parler:Divya|buzurg aurat||gusse mein".
"""
import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time

from . import odia
from .hinglish import to_devanagari

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, ".venv-parler")
READY = os.path.join(ENV, "ready.json")
LOG = os.path.join(ENV, "worker.log")
NAMES = {"Rohit": "male", "Divya": "female", "Aman": "male", "Rani": "female", "Manas": "male", "Debjani": "female"}
ODIA = {"Manas", "Debjani"}  # every Odia speaker on the model card; the others speak Hindi
IDLE = 180  # seconds without a line before the helper closes


def env_python():
    return os.path.join(ENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(ENV, "bin", "python")


def _ready():
    try:
        with open(READY, encoding="utf-8") as f:
            r = json.load(f)
        return r if os.path.isfile(os.path.join(r["model"], "model.safetensors")) and os.path.isdir(r["tokenizer"]) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def available():
    return os.path.isfile(env_python()) and _ready() is not None


def split_how(voice):
    """"parler:Rohit|bhaari||Gusse  mein" -> ("parler:Rohit|bhaari", "gusse mein"). Works for every kind of voice."""
    base, cut, how = voice.rpartition("||")
    if not cut:
        return voice, ""
    return base, " ".join(how.lower().split())[:100]


def with_how(voice, how):
    return f"{voice}||{how}" if how else voice


def split(voice):
    """"parler:divya| Buzurg  aurat " -> ("Divya", "buzurg aurat")"""
    name, _, desc = split_how(voice)[0][len("parler:"):].partition("|")
    name = next((n for n in NAMES if n.lower() == name.strip().lower()), "Divya")
    return name, " ".join(desc.lower().split())[:300]


def clean(voice):
    """The same voice and description always give the same name, so a saved clip is found again."""
    name, desc = split(voice)
    return with_how(f"parler:{name}" + (f"|{desc}" if desc else ""), split_how(voice)[1])


def spare(voice):
    """The Piper voice that speaks when this one can't."""
    return "hi_IN-rohan-medium" if NAMES[split(voice)[0]] == "male" else "hi_IN-priyamvada-medium"


def script_text(text, voice):
    """The line in the script its speaker reads: Roman letters become Odia or Hindi script."""
    return odia.to_odia(text) if split(voice)[0] in ODIA else to_devanagari(text)


def spare_text(text, voice):
    """The line for the Piper voice that steps in. There is no Odia one, so a Hindi voice reads the Odia words in Hindi script."""
    return to_devanagari(script_text(text, voice)) if split(voice)[0] in ODIA else text


# ---- description: the model only understands English, so Roman Hinglish words are turned into English ones ----
_B, _E = r"(?<![\w])(?:", r")(?![\w])"
RULES = [  # (group, English, words). The first match in a group wins.
    ("volume", "loud", r"(?:tez|oonchi|unchi|zor ki) awa+z(?: mein| me)?|zor(?: zor)? se|jor(?: jor)? re|chilla\w*|loud(?:ly)?|जोर से|ज़ोर से"),
    ("volume", "whispering", r"phus\w*|fus ?fus\w*|whisper\w*"),
    ("volume", "soft", r"dh[ie]+mi awa+z(?: mein| me)?|halki awa+z(?: mein| me)?|soft(?:ly)?|quiet(?:ly)?"),
    ("age", "elderly", r"bu[zj]urg\w*|bu+dh+[aie]\w*|boodh+[aie]\w*|old|elderly|aged|dad[aiu]\w*|nan[aiu]|बुज़ुर्ग|बुजुर्ग|बूढ़[ाी]|दादी|दादा"),
    ("age", "middle-aged", r"adhed|middle[- ]aged"),
    ("age", "young child-like", r"bach+\w*|chh?ot[ai] (?:ladk[ai]|bach\w*)|child\w*|kid|बच्च[ाीे]"),
    ("age", "young", r"jawa+n|naujawa+n|young|teen\w*|ladk[aie]|जवान|लड़क[ाी]"),
    ("pace", "very slowly", r"(?:bahut|bohot|kaafi|ekdam) (?:dh[ie]+re|slow|a+hista)|dh[ie]+re[ -]dh[ie]+re|very slow(?:ly)?|बहुत धीरे"),
    ("pace", "slowly", r"dh[ie]+re|a+ra+m se|a+hist[ae]|slow(?:ly)?|ruk ruk(?: ke| kar)?|धीरे"),
    ("pace", "very fast", r"(?:bahut|bohot|kaafi) (?:tez|jaldi|fast)|very fast"),
    ("pace", "fast", r"tez|tezi se|jaldi(?: jaldi)?|fast|quick(?:ly)?|तेज़?|जल्दी"),
    ("pitch", "low-pitched, deep", r"bha+ri|gehr[ai]|mot[ai] awa+z|mot[ai]|deep|low(?:[- ]pitch(?:ed)?)?|heavy|भारी|गहरी"),
    ("pitch", "high-pitched", r"patl[ai](?: awa+z)?|mahee?n|high(?:[- ]pitch(?:ed)?)?|squeaky|पतली"),
    ("tone", "angry", r"guss\w*|naraz|raga|ragi\w*|angry|गुस्स\w*"),
    ("tone", "sad", r"uda+s|dukh[ia]?|rot[ai]|sad|ron[ae]\w*|उदास|दुखी"),
    ("tone", "scared, trembling", r"dar+[aie]\w*|darr|darpok|scared|ka+np\w*|ghabr\w*|डर\w*"),
    ("tone", "surprised", r"haira+n|chau?nk\w*|surprised|हैरान"),
    ("tone", "very happy and excited", r"josh\w*|excited|energetic|joshila|उत्साह\w*"),
    ("tone", "happy, cheerful", r"khush\w*|khusi\w*|hans\w*|happy|cheerful|खुश|ख़ुश"),
    ("tone", "playful, funny", r"maza+k\w*|maz?ed?a+r|shara+rat\w*|natkhat|funny|playful|नटखट"),
    ("tone", "gentle, loving", r"pya+r\w*|mamta|nara?m|meeth[ai]|mithi|gentle|kind|sweet|warm|प्यार\w*|मीठी"),
    ("tone", "calm", r"sha+nt|thand[ae]\w*|calm|शांत"),
    ("tone", "serious, commanding", r"gambhir|sakht|serious|strict|commanding|गंभीर|सख्त"),
    ("tone", "monotone", r"seedh[ai] awa+z|monotone|robot\w*"),
    ("gender", "female", r"aurat|mahila|ladki|dadi|nani|ma+n?|mummy|woman|female|girl|lady|औरत|लड़की|दादी"),
    ("gender", "male", r"a+dmi|mard|ladka|dada|nana|papa|man|male|boy|आदमी|लड़का|दादा"),
]
# more words for how one line is spoken. Not used for a character's description, so voices that are in use stay as they are
HOW_RULES = [
    ("pace", "fast", r"urgent\w*|hadbad\w*|harbad\w*"),  # an urgent line is also a quick one, in every voice
    ("tone", "urgent, tense", r"urgent\w*|hadbad\w*|harbad\w*|tense"),
    ("tone", "confused", r"confus\w*|uljh\w*"),
    ("tone", "curious", r"curious\w*|utsuk\w*|jigyas\w*"),
    ("tone", "relieved", r"relie\w*|ra+hat"),
    ("tone", "playful, funny", r"joking\w*|teasing\w*"),
    ("volume", "loud", r"chee?kh\w*|shout\w*|scream\w*|yell\w*|चिल्ला\w*"),
    ("volume", "whispering", r"kaan mein|फुसफुसा\w*"),
    ("tone", "angry", r"angrily|furious\w*|chidh?\w*|chi[rd]\w*|jhalla\w*|irritated|annoyed"),
    ("tone", "sad, tearful", r"rote|ro ro|ro (?:ke|kar)|ro rah[aei]|cry\w*|sobbing|tearful\w*|रोते"),
    ("tone", "sad", r"sadly|dukh\w*|ni?ra+sh\w*|ma+yus\w*|disappointed|emotional|bhavuk\w*"),
    ("tone", "scared, trembling", r"dar|darte|afraid|fearful\w*|terrified|nervous\w*|घबरा\w*"),
    ("tone", "worried", r"pareshan\w*|chinta\w*|worried|anxious\w*|tension"),
    ("tone", "surprised", r"ascharya\w*|shock\w*|surprise"),
    ("tone", "very happy and excited", r"excitement|excitedly|utsa+h\w*|thrilled"),
    ("tone", "happy, cheerful", r"happily|muskura\w*|smiling|laugh\w*|हँस\w*|हंस\w*"),
    ("tone", "sarcastic, mocking", r"ta+na|ta+ne|vyang\w*|sarcas\w*|mocking\w*|chida+\w*|mazak uda\w*"),
    ("tone", "shy, hesitant", r"sharma\w*|shy|jhijhak\w*|hichkich\w*|hesitant\w*"),
    ("tone", "proud, confident", r"garv\w*|ghamand\w*|akad\w*|proud\w*|confident\w*|confidence"),
    ("tone", "tired, weak", r"thak\w*|tired|weak\w*|kamzor\w*|sleepy|neend mein"),
    ("tone", "pleading, desperate", r"gidgida\w*|vinti|minnat\w*|pleading\w*|begging|desperate\w*"),
    ("tone", "mysterious, suspenseful", r"raaz\w*|rahasya\w*|myster\w*|suspense\w*"),
    ("tone", "gentle, loving", r"gently|loving(?:ly)?|romantic\w*|dula+r\w*"),
    ("tone", "calm", r"calmly|a+ra+m"),
    ("tone", "serious, commanding", r"seriously|sakhti|hukum\w*|dhamki\w*|threatening\w*|warning"),
]
RULES, HOW_RULES = ([(g, e, re.compile(_B + w + _E)) for g, e, w in rules] for rules in (RULES, HOW_RULES + RULES))
NOT_BEFORE = re.compile(r"(?:^|\s)(?:not|no|bina|without)\s+(?:\w+\s+)?$")
NOT_AFTER = re.compile(r"^\s+(?:awa+z\s+)?(?:nahi+n?|na|mat|नहीं)(?!\w)")
SMALL = set("""a an the and or of in is with but very voice speaks speak speaking tone who he she her his at to
hai hain ho hota hoti aur ya ki ka ke ko se me mein par jo jaise jaisi jaisa wala wali thoda thodi bahut bohot kaafi ekdam
bolta bolti bolte bolo bole awaz awaaz awaj me ek uski uska nahi nahin mat na hua hui hue रहता है और की का के में से बोलती बोलता आवाज़ आवाज एक kar karke hokar hoke maarte marte saath andaaz andaz lehje style very really katha kathaa kahe kuhe kahanti loka swara re ru bhali tike""".split())
ENGLISH = {"voice", "speaks", "speaking", "speaker", "with", "tone", "the", "pitch", "pace", "accent", "slightly", "delivery"}


def _read(desc, rules):
    """What the words mean ({"tone": "angry"}), and the text that was not understood."""
    got, left = {}, desc
    for group, english, rx in rules:
        for m in rx.finditer(desc):
            left = left.replace(m.group(0), " ", 1)
            if group not in got and not NOT_BEFORE.search(desc[:m.start()]) and not NOT_AFTER.search(desc[m.end():]):
                if group == "pace" and got.get("volume") == "loud" and re.match(r"tez", m.group(0)) and \
                        re.match(r"\s+awa+z", desc[m.end():]):
                    continue  # "tez awaaz" is loud, not fast
                got[group] = english
    return got, left


def _odd(left):
    return list(dict.fromkeys(w for w in re.findall(r"[^\W\d_][\w\u0900-\u097f\u0b00-\u0b7f]*", left) if w not in SMALL))


def delivery(how):
    """How one line is spoken: {"tone": "angry", "volume": "loud", "pace": "fast"}, and the words that were not understood."""
    got, left = _read(how.lower(), HOW_RULES)
    return {k: v for k, v in got.items() if k in ("tone", "volume", "pace", "pitch")}, _odd(left)


def traits(desc):
    """What a character's description fixes: {"pitch": "low-pitched, deep", "age": "elderly"}"""
    return _read(" ".join(desc.lower().split()), RULES)[0]


def describe(voice):
    """The English sentence for the model, and a hint about anything that was not understood."""
    name, desc = split(voice)
    female = NAMES[name] == "female"
    end = "The recording is of very high quality, with very clear audio, very close up and almost no background noise."
    words = re.findall(r"[^\W\d_][\w\u0900-\u097f\u0b00-\u0b7f]*", desc)
    line, _ = delivery(split_how(voice)[1])
    if desc.isascii() and len(ENGLISH & set(words)) >= 2:  # already English: used as it is
        now = ", ".join(line[k] for k in ("tone", "volume", "pace", "pitch") if k in line)
        return f"{name} speaks. {desc[0].upper() + desc[1:].rstrip('. ')}. {f'Right now the delivery is {now}. ' if now else ''}{end}", ""
    got, left = _read(desc, RULES)
    got.update(line)  # how this line is spoken wins over how the character normally speaks
    age = got.get("age")
    who = ""
    if age == "young child-like":
        who = ", with a young child-like voice,"
    elif age:
        who = f", {'an' if age[0] in 'aeiou' else 'a'} {age} {'woman' if female else 'man'},"
    how = got.get("pace") or "at a moderate pace"
    if how == "fast":
        how = "at a fast pace"
    elif how == "very fast":
        how = "at a very fast pace"
    adj = [x for x in (got.get("pitch"), {"soft": "soft", "loud": "loud", "whispering": "whispering"}.get(got.get("volume"))) if x]
    tone = got.get("tone")
    adj.append("monotone" if tone == "monotone" else "expressive")
    adj = ", ".join(adj)
    said = f"{name}{who} speaks {how} with {'an' if adj[0] in 'aeiou' else 'a'} {adj} voice"
    if tone and tone != "monotone":
        said += f" in {'an' if tone[0] in 'aeiou' else 'a'} {tone} tone"
    hint = []
    if got.get("gender") and got["gender"] != NAMES[name]:
        hint.append(f"{name} is a {NAMES[name]} voice. For a {got['gender']} one pick {('Manas' if female else 'Debjani') if name in ODIA else 'Rohit or Aman' if female else 'Divya or Rani'}.")
    odd = _odd(left)
    if odd:
        hint.append("Not understood, so left out: " + ", ".join(odd) + ".")
    return f"{said}. {end}", " ".join(hint)


# ---- the helper program ----
_lock = threading.RLock()
_proc = None
_out = None
_used = 0.0
device = None


def running():
    return _proc is not None and _proc.poll() is None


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
    """The app is closing: do not wait for a line that is being made."""
    if _proc is not None and _proc.poll() is None:
        _proc.kill()


def _reader(pipe, q):
    for line in pipe:
        q.put(line)
    q.put(None)


def _answer(seconds):
    try:
        line = _out.get(timeout=seconds)
    except queue.Empty:
        _proc.kill()
        raise RuntimeError("it took too long")
    if line is None:
        raise RuntimeError("the voice program closed, perhaps because memory ran out")
    r = json.loads(line)
    if not r.get("ok"):
        raise RuntimeError(r.get("error") or "unknown problem")
    return r


def _start():
    global _proc, _out, device
    if running():
        return
    r = _ready()
    with open(LOG, "w", encoding="utf-8") as log:
        _proc = subprocess.Popen([env_python(), os.path.join(ROOT, "studio", "parler_worker.py"), r["model"], r["tokenizer"]],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True, encoding="utf-8",
                                 env={**os.environ, "PYTHONUTF8": "1"}, creationflags=0x08000000 if os.name == "nt" else 0)
    _out = queue.Queue()
    threading.Thread(target=_reader, args=(_proc.stdout, _out), daemon=True).start()
    try:
        device = _answer(900).get("device")
    except Exception:
        stop()
        raise
    threading.Thread(target=_idle, args=(_proc,), daemon=True).start()


def _idle(proc):
    while proc.poll() is None:
        time.sleep(5)
        with _lock:
            if proc is _proc and time.time() - _used > IDLE:
                return stop()


def parts(text):
    """The model makes at most about 30 seconds at once, so a long text is cut at the end of sentences."""
    out = []
    for s in re.findall(r"[^।.!?]+[।.!?]*\s*", text) or [text]:
        while len(s) > 220:
            cut = max(s.rfind(",", 60, 220), s.rfind(" ", 60, 220))
            cut = 220 if cut < 0 else cut + 1
            out.append(s[:cut])
            s = s[cut:]
        if out and len(out[-1]) + len(s) <= 160:
            out[-1] += s
        else:
            out.append(s)
    return [x.strip() for x in out if x.strip()] or [text]


def speak(text, voice, out_path):
    """Make one clip. Returns seconds."""
    global _used
    text = script_text(text, voice)
    caption, _ = describe(voice)
    seed = int(hashlib.sha1(describe(split_how(voice)[0])[0].encode("utf-8")).hexdigest()[:7], 16)  # one voice sounds the same in every line, also in an angry one
    with _lock:
        _used = time.time()
        _start()
        _proc.stdin.write(json.dumps({"text": parts(text), "caption": caption, "seed": seed, "out": os.path.abspath(out_path)}) + "\n")
        _proc.stdin.flush()
        try:
            return _answer(1200)["seconds"]
        finally:
            _used = time.time()


# ---- one-time setup started from the page ----
SETUP = {"running": False, "done": False, "ok": False, "step": "", "log": []}


def status():
    return {"ready": available(), "names": [[n, g, "Odia" if n in ODIA else "Hindi"] for n, g in NAMES.items()], "running": SETUP["running"]}


def setup_state():
    return {**SETUP, "log": SETUP["log"][-14:], "ready": available()}


def start_setup():
    if SETUP["running"]:
        return
    SETUP.update(running=True, done=False, ok=False, step="Starting", log=[])

    def work():
        ok = False
        try:
            p = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "setup_parler.py")], cwd=ROOT, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                 env={**os.environ, "PYTHONUTF8": "1"}, creationflags=0x08000000 if os.name == "nt" else 0)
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
