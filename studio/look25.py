"""The "Make 2.5D copy" button: paints new pictures for a character with tools/make25.py, in a process of its own.

The character's own pictures are only read. The new ones get new names in the uploads folder. One character at a time, others wait.
"""
import atexit
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "make25.py")
KEY = re.compile(r"^(img|[a-z]+(_[a-z]+)?)$")
FILE = re.compile(r"^[A-Za-z0-9_-]+\.(png|jpe?g|webp|gif)$", re.I)
LIMIT = 600  # seconds for one character
JOBS, LOCK, TURN, RUNNING = {}, threading.Lock(), threading.Lock(), set()
atexit.register(lambda: [p.kill() for p in list(RUNNING)])


def start(parts, uploads):
    """parts: {"head": "id of its picture" ...}, or {"img": ...} for a character that is one picture. Returns the job id."""
    if not isinstance(parts, dict) or not parts or len(parts) > 60:
        raise ValueError("This character has no pictures.")
    files = {}
    for k, name in parts.items():
        if not KEY.match(str(k)) or not FILE.match(str(name)):
            raise ValueError(f"The picture \"{str(k)[:40]}\" cannot be used. PNG, JPG and WEBP work.")
        files[k] = os.path.join(uploads, name)
        if not os.path.isfile(files[k]):
            raise ValueError(f"The picture \"{k}\" is missing on this computer. Import the character again.")
    jid = uuid.uuid4().hex[:12]
    with LOCK:
        for old in [j for j, s in JOBS.items() if s["state"] in ("done", "error") and time.time() - s["at"] > 3600]:
            del JOBS[old]
        JOBS[jid] = {"state": "waiting", "done": 0, "total": len(files), "at": time.time()}
    threading.Thread(target=run, args=(JOBS[jid], files, uploads), daemon=True).start()
    return jid


def state(jid):
    s = JOBS.get(jid)
    return {k: v for k, v in s.items() if k != "at"} if s else {"state": "error", "error": "Puppet Studio was started again in between. Press the button once more."}


def run(job, files, uploads):
    names = {k: uuid.uuid4().hex[:12] + ".png" for k in files}
    out = {k: os.path.join(uploads, n) for k, n in names.items()}
    with TURN:
        job["state"] = "working"
        try:
            p = subprocess.Popen([sys.executable, TOOL, "app"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
                                 env={**os.environ, "PYTHONIOENCODING": "utf-8"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            RUNNING.add(p)
            err = []
            reader = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)
            reader.start()
            late = threading.Timer(LIMIT, p.kill)
            late.start()
            try:
                p.stdin.write(json.dumps({"files": files, "out": out}))
                p.stdin.close()
                for line in p.stdout:
                    if line.startswith("painted "):
                        job["done"] = int(line.split()[1])
                code = p.wait()
            finally:
                slow = not late.is_alive()
                late.cancel()
                RUNNING.discard(p)
            reader.join(5)
            if code or not all(os.path.isfile(f) for f in out.values()):
                text = "".join(err).strip()
                if "ModuleNotFoundError" in text:
                    raise RuntimeError("numpy, scipy and pillow are needed. Close Puppet Studio, run  .venv/Scripts/python -m pip install numpy scipy pillow  and start it again.")
                raise RuntimeError("It took too long and was stopped." if slow else (text.splitlines() or ["the painting stopped"])[-1][:300])
            job["files"] = {k: {"id": n, "url": "/files/uploads/" + n} for k, n in names.items()}
            job["state"] = "done"
        except Exception as e:
            for f in out.values():  # only the new, half finished pictures
                if os.path.isfile(f):
                    os.remove(f)
            job["error"] = str(e)
            job["state"] = "error"
        job["at"] = time.time()
