"""Keeps the character lists of AI-STORY-GUIDE.md complete.

When a character is saved that the guide does not know, it is added in three places: the table of
section 4, CHARS in build_zip.py (section 13) and TAKEN in check_character.py (section 16).
It only adds. A row that is already there is never changed or removed, so your own words stay.
"""
import colorsys
import os
import re
import subprocess
import threading
from collections import Counter

from . import audio

LOCK = threading.Lock()
TABLE = re.compile(r"(### Characters\r?\n.*?\| Name \|[^\n]*\n\|[-| ]+\|\r?\n)((?:\|[^\n]*\n)+)", re.S)
CHARS = re.compile(r'(CHARS = """)([^"]*)(""")')
TAKEN = re.compile(r'(TAKEN = """)([^"\r\n]*)(\r?\n)')
TABLE3D = re.compile(r"(### 3D characters\r?\n.*?\| Name \|[^\n]*\n\|[-| ]+\|\r?\n)((?:\|[^\n]*\n)+)", re.S)  # section 17
COUNT = re.compile(r"These \d+ characters are saved in the app")
# a name with one of these breaks the table, the programs of the guide, or a script line
BAD_NAME = re.compile(r'[|"`\\:()<>\x00-\x1f]')


def clean(text, limit=120):
    """Text from a character's json, safe inside one table cell."""
    return re.sub(r"\s+", " ", re.sub(r"[|`<>\\\x00-\x1f]", " ", text)).strip(" .")[:limit].strip() if isinstance(text, str) else ""


def colour(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h *= 360
    if v < .2:
        return "black"
    if s < .16:
        return "white" if v > .82 else "grey"
    if h < 12 or h >= 345:
        return ("pink" if s < .5 and v > .75 else "maroon" if v < .6 else "red")
    if h < 45:
        return "cream" if s < .35 and v > .8 else "brown" if v < .72 or s < .6 else "orange"
    if h < 68:
        return "cream" if s < .35 and v > .8 else "yellow" if v > .6 else "olive"
    if h < 165:
        return "green"
    if h < 195:
        return "teal"
    if h < 250:
        return "dark blue" if v < .45 else "light blue" if s < .45 else "blue"
    return "purple" if h < 300 else "pink"


def main_colours(ref, uploads, most=1):
    """Names of the biggest colours of a picture, [] when it can't be read. ffmpeg reads PNG, JPG and WEBP."""
    path = os.path.join(uploads, os.path.basename(str((ref or {}).get("id") or "")))
    exe = audio.ffmpeg_path()
    if not exe or not os.path.isfile(path):
        return []
    try:
        raw = subprocess.run([exe, "-loglevel", "error", "-i", path, "-frames:v", "1", "-vf", "scale=48:48:flags=neighbor",
                              "-f", "rawvideo", "-pix_fmt", "rgba", "-"], capture_output=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    # dark brown lines around the pieces are not a colour of the clothes
    seen = Counter(colour(*raw[i:i + 3]) for i in range(0, len(raw) - 3, 4)
                   if raw[i + 3] > 200 and not (max(raw[i:i + 3]) < 60 and raw[i] > raw[i + 2]))
    total = sum(seen.values())
    return [n for n, c in seen.most_common(most) if c >= total * .2]


def looks(ch, uploads):
    """What the character looks like: its own words if it has them, else the colours of its pictures."""
    about = ch.get("about") if isinstance(ch.get("about"), dict) else {}
    text, kind = clean(about.get("looks_like")), ch.get("kind")
    if not text and kind == "parts":
        parts = ch.get("parts") if isinstance(ch.get("parts"), dict) else {}
        pick = lambda *names: next((parts[k] for n in names for k in (n, n + "_l", n + "_r") if parts.get(k)), None)
        top, legs = main_colours(pick("body"), uploads, 2), main_colours(pick("thigh", "leg"), uploads)
        text = ", ".join(x for x in (top and " and ".join(top) + " top", legs and legs[0] + " lower clothes") if x)
    elif not text and kind == "image":
        text = " and ".join(main_colours(ch.get("img"), uploads, 2))
    elif not text and kind == "rig":
        c, bits = ch.get("colors") if isinstance(ch.get("colors"), dict) else {}, []
        for key, word in (("shirt", "top"), ("pants", "trousers")):
            m = re.fullmatch(r"#([0-9a-fA-F]{6})", str(c.get(key)))
            if m:
                bits.append(colour(*bytes.fromhex(m[1])) + " " + word)
        text = ", ".join((["long hair"] if c.get("long") else []) + bits)
    text = text or "added by the user"
    if kind == "parts" and isinstance(ch.get("parts"), dict) and (ch["parts"].get("eyes_normal") or ch["parts"].get("layer_face")):
        text += ". Moving face"
    if ch.get("look") == "2.5d":
        text += ". 2.5D look"
    if kind == "image":
        text += ". One picture: moves as a whole, no arms, legs or poses"
    return text


def sync_3d(text, library):
    """The same for the 3D characters. They have a table of their own, because 2D and 3D stories never share characters."""
    table = TABLE3D.search(text)
    if not table:
        return text, []
    nl = "\r\n" if table[1].endswith("\r\n") else "\n"
    known = {re.sub(r"[`*]", "", row.split("|")[1]).strip().lower() for row in table[2].splitlines()}
    rows, added = "", []
    for ch in library:
        name = str(ch.get("name") or "").strip()
        if not name or BAD_NAME.search(name) or name.lower() in known:
            continue
        about = ch.get("about") if isinstance(ch.get("about"), dict) else {}
        rows += f"| `{name}` | {clean(about.get('looks_like')) or '3D model added by the user'} | {clean(about.get('good_for')) or 'any role that fits the look'} |{nl}"
        known.add(name.lower())
        added.append(name)
    return text[:table.end()] + rows + text[table.end():], added


def sync(path, library, uploads):
    """Add every saved character the guide does not know. Returns the names added to the table."""
    with LOCK:
        with open(path, encoding="utf-8", newline="") as f:
            old = text = f.read()
        table = TABLE.search(text)
        if not table:
            raise ValueError("the character table of section 4 was not found")
        nl = "\r\n" if table[1].endswith("\r\n") else "\n"
        known = {re.sub(r"[`*]", "", row.split("|")[1]).strip().lower() for row in table[2].splitlines()}
        rows, names, added = "", [], []
        models, library = [c for c in library if c.get("kind") == "model"], [c for c in library if c.get("kind") != "model"]
        for ch in library:
            name = str(ch.get("name") or "").strip()
            if not name or BAD_NAME.search(name) or name.lower() in {n.lower() for n in names}:
                continue
            names.append(name)
            if name.lower() in known:
                continue
            about = ch.get("about") if isinstance(ch.get("about"), dict) else {}
            rows += f"| `{name}` | {looks(ch, uploads)} | {clean(about.get('good_for')) or 'any role that fits the look'} |{nl}"
            added.append(name)
        if rows:
            text = text[:table.end()] + rows + text[table.end():]
            text = COUNT.sub(f"These {len(known) + len(added)} characters are saved in the app", text, count=1)

        def more(m):  # the name lists inside the two programs
            have = {x.strip().lower() for x in m[2].split("|")}
            return m[1] + "|".join([m[2]] + [n for n in names if n.lower() not in have]) + m[3]
        text = TAKEN.sub(more, CHARS.sub(more, text, count=1), count=1)
        text, more_3d = sync_3d(text, models)
        added += more_3d
        if text != old:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            os.replace(tmp, path)
        return added
