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

WEB = os.path.join(ROOT, "web")
BUILTIN_SOUNDS = os.path.join(ROOT, "sounds")
DATA = os.path.join(ROOT, "data")
DIRS = {k: os.path.join(DATA, k) for k in ("uploads", "sounds", "voices", "voices_custom", "renders", "work")}
for d in DIRS.values():
    os.makedirs(d, exist_ok=True)
db = DB(os.path.join(DATA, "puppet_studio.db"))
IMPORTED = db.import_old_files(os.path.join(DATA, "projects"))

SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SAFE_FILE = re.compile(r"^[A-Za-z0-9 _.()-]{1,120}$")
mimetypes.add_type("video/webm", ".webm")
mimetypes.add_type("audio/wav", ".wav")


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


def clip_path(text, voice):
    """Where the clip of this line in this voice is kept. The name depends only on the text and the voice, so it is found again after a restart."""
    kind = "nat" if voice.startswith("natural:") else "clone" if voice.startswith("clone:") else "tts"
    key = hashlib.sha1(f"{voice}\n{text}".encode("utf-8")).hexdigest()[:16]
    return os.path.join(DIRS["work"], f"{kind}_{key}.wav")


def saved_clip(text, voice):
    """The clip that is already on disk for this line, or None. Never makes a new one."""
    p = clip_path(text, voice)
    if os.path.isfile(p):
        return p
    if voice.startswith("natural:"):
        spare = None if clone.available() else "hi_IN-rohan-medium"
    elif voice.startswith("clone:"):
        cv = db.custom_voice(voice[6:])
        spare = None if cv and clone.available() else "en_US-lessac-medium" if (cv or {}).get("language") == "en" else "hi_IN-rohan-medium"
    else:
        spare = None
    p = spare and clip_path(text, spare)  # the voice that speaks when this one is not set up
    return p if p and os.path.isfile(p) else None


CLIP_LOCKS = {}
CLIP_LOCKS_LOCK = threading.Lock()


def tts_file(text, voice):
    """Like make_clip, but if the same line is already being made, wait for it instead of making it twice."""
    with CLIP_LOCKS_LOCK:
        lock = CLIP_LOCKS.setdefault(clip_path(text, voice), threading.Lock())
    with lock:
        return make_clip(text, voice)


def make_clip(text, voice):
    """Returns (wav path, seconds, note). A custom voice falls back to Piper if it can't run."""
    note = ""
    if voice.startswith("natural:"):
        lively = voice.endswith("-lively")
        key = hashlib.sha1(f"{voice}\n{text}".encode("utf-8")).hexdigest()[:16]
        out = os.path.join(DIRS["work"], f"nat_{key}.wav")
        if os.environ.get("PUPPET_FAKE_VOICE"):
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=520:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        if not clone.available():
            voice, note = "hi_IN-rohan-medium", "The natural voice needs the one-time setup in the Audio tab, so a normal voice was used."
        else:
            try:
                if not os.path.isfile(out):
                    secs = clone.speak(text, None, out, "hi", 0.8 if lively else 0.5)
                    db.add_clip(key, voice, text, os.path.basename(out), secs)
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
            key = hashlib.sha1(f"{voice}\n{text}".encode("utf-8")).hexdigest()[:16]
            out = os.path.join(DIRS["work"], f"clone_{key}.wav")
            audio.run_ffmpeg(["-f", "lavfi", "-i", f"sine=frequency=660:duration={0.3 + 0.06 * len(text):.2f}", "-ar", "24000", out])
            return out, audio.wav_seconds(out), ""
        elif not clone.available():
            voice, note = fallback, "Custom voices need the extra setup (see README), so a normal voice was used."
        else:
            key = hashlib.sha1(f"{voice}\n{text}".encode("utf-8")).hexdigest()[:16]
            out = os.path.join(DIRS["work"], f"clone_{key}.wav")
            if not os.path.isfile(out):
                try:
                    secs = clone.speak(text, os.path.join(DIRS["voices_custom"], cv["file"]), out, lang)
                    db.add_clip(key, voice, text, os.path.basename(out), secs)
                except Exception as e:
                    voice, note = fallback, f"The custom voice failed ({str(e)[:80]}), so a normal voice was used."
            if not note:
                return out, audio.wav_seconds(out), ""
    key = hashlib.sha1(f"{voice}\n{text}".encode("utf-8")).hexdigest()[:16]
    out = os.path.join(DIRS["work"], f"tts_{key}.wav")
    if not os.path.isfile(out):
        secs = audio.speak(text, voice, out, DIRS["voices"])
        db.add_clip(key, voice, text, os.path.basename(out), secs)
    return out, audio.wav_seconds(out), note


def render(body):
    """Make voices for every line, add sounds, mix, and merge with the recorded video."""
    script = body.get("script") or {}
    total = float(script.get("duration") or 1)
    name = safe_name(body.get("name") or "video", "video").replace(" ", "_")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    notes, clips = [], []
    for line in script.get("dialogue", []):
        text = str(line.get("text", "")).strip()
        if not text:
            continue
        path, secs, note = tts_file(str(line.get("speak") or "").strip() or text, line.get("voice") or "hi_IN-rohan-medium")
        if note and note not in notes:
            notes.append(note)
        if secs > float(line["end"]) - float(line["start"]) + 0.3:
            notes.append(f'"{text[:40]}" takes {secs:.1f}s, longer than its bubble')
        clips.append((path, float(line["start"]), float(line.get("volume", 1))))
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


def import_zip(data, need_manifest=False):
    """Copy every picture in a zip into the uploads folder.

    Nothing is unpacked by its own path: each picture gets a new random file name,
    and only its folder and file name inside the zip are sent back, so the page can
    group pictures into characters (one folder per character).
    """
    if not data:
        raise ValueError("The zip file is empty.")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("This is not a zip file.")
    out, packs, total, manifest = [], [], 0, None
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
        for info in zf.infolist():
            name = info.filename.replace("\\", "/")
            parts = [x for x in name.split("/") if x]
            if info.is_dir() or not parts or "__MACOSX" in parts or any(x.startswith(".") for x in parts):
                continue
            ext = os.path.splitext(parts[-1])[1].lower()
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
    if not out and not manifest:
        raise ValueError("No pictures (PNG, JPG, WEBP or GIF) were found in this zip.")
    return {"files": out, "packs": packs[:200], "manifest": manifest}


def manifest_zip(req):
    """A zip with manifest.json and the pictures it uses. Pictures come only from the uploads folder."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(req.get("manifest"), ensure_ascii=False, indent=2))
        for f in (req.get("files") or [])[:800]:
            src = os.path.join(DIRS["uploads"], os.path.basename(str(f.get("id") or "")))
            name = "images/" + os.path.basename(str(f.get("path") or ""))
            if not os.path.isfile(src):
                raise ValueError(f"The picture {name} is missing from the uploads folder.")
            zf.write(src, name)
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
        if path.endswith(".html"):
            self.send_header("Cache-Control", "no-store")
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

    # ---- routes ----
    def do_GET(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        p = unquote(u.path)
        if p in ("/", "/index.html"):
            return self.send_file(os.path.join(WEB, "index.html"))
        if p == "/api/ping":
            return self.send_json({"ok": True, "piper": audio.piper_ok(), "ffmpeg": bool(audio.ffmpeg_path()),
                                   "voices": audio.installed_voices(DIRS["voices"])})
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
        if p == "/api/custom_voices":
            return self.send_json({"voices": db.custom_voices(), "ready": clone.available(), "device": clone.device() if clone.available() else None})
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
            return self.send_json({"ok": True})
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
            if u.path == "/api/import_zip":
                return self.send_json(import_zip(self.body(), q.get("manifest") == "1"))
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
                    audio.run_ffmpeg(["-i", raw, "-ac", "1", "-ar", "24000", "-af",
                                      "silenceremove=start_periods=1:start_threshold=-45dB,loudnorm", "-t", "20", dst])
                finally:
                    os.remove(raw)
                secs = audio.wav_seconds(dst)
                if secs < 3:
                    os.remove(dst)
                    return self.fail("The recording is too short. Record 8 to 15 seconds of clear speech.")
                lang = q.get("language", "hi") if q.get("language") in ("hi", "en") else "hi"
                name = (q.get("name") or "My voice").strip()[:40] or "My voice"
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


def main():
    ap = argparse.ArgumentParser(description="Puppet Studio, local version")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{a.port}/"
    print("\n  Puppet Studio is running.")
    print(f"  Open {url} in Chrome (it should open by itself).")
    print(f"  Voices: {'ready' if audio.piper_ok() else 'NOT ready: run  pip install -r requirements.txt'}")
    print(f"  ffmpeg: {'ready' if audio.ffmpeg_path() else 'NOT ready: run  pip install -r requirements.txt'}")
    print(f"  Custom voices: {'ready on ' + clone.device() if clone.available() else 'not set up (optional, see README)'}")
    print(f"  Database: {os.path.join(DATA, 'puppet_studio.db')}")
    if IMPORTED:
        print(f"  Moved {IMPORTED} saved project(s) into the database.")
    print("  Keep this window open while you work. Press Ctrl+C to stop.\n")
    if audio.piper_ok() and not os.environ.get("PUPPET_FAKE_VOICE"):
        threading.Thread(target=audio.prepare_default_voices, args=(DIRS["voices"],), daemon=True).start()
    if not a.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")


if __name__ == "__main__":
    main()
