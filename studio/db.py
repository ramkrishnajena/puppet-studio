"""Local SQLite database for Puppet Studio: data/puppet_studio.db.

Everything you make is stored here: projects, scenes (stories), characters, assets,
dialogue lines, sounds, voices made, and final videos. Image and sound files stay
as normal files in the data folder; the database keeps their names and details.
"""
import json
import os
import shutil
import sqlite3
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY, name TEXT, aspect TEXT, created REAL, updated REAL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scenes (
  id TEXT PRIMARY KEY, project_id TEXT, position INTEGER, name TEXT, background TEXT, script TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS characters (
  id TEXT PRIMARY KEY, project_id TEXT, name TEXT, kind TEXT, voice TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS assets (
  id TEXT PRIMARY KEY, project_id TEXT, type TEXT, name TEXT, file TEXT, created REAL, data TEXT);
CREATE TABLE IF NOT EXISTS dialogue (
  project_id TEXT, scene_id TEXT, position INTEGER, start REAL, character TEXT, text TEXT, speak TEXT, voice TEXT);
CREATE TABLE IF NOT EXISTS sounds (
  name TEXT PRIMARY KEY, file TEXT, created REAL);
CREATE TABLE IF NOT EXISTS voice_clips (
  key TEXT PRIMARY KEY, voice TEXT, text TEXT, file TEXT, seconds REAL, created REAL);
CREATE TABLE IF NOT EXISTS renders (
  id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, name TEXT, video_file TEXT, audio_file TEXT,
  duration REAL, clips INTEGER, notes TEXT, created REAL);
CREATE TABLE IF NOT EXISTS custom_voices (
  id TEXT PRIMARY KEY, name TEXT, file TEXT, language TEXT, seconds REAL, consent INTEGER, created REAL);
CREATE TABLE IF NOT EXISTS library (
  id TEXT PRIMARY KEY, name TEXT, kind TEXT, created REAL, updated REAL, data TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS scenes_p ON scenes(project_id);
CREATE INDEX IF NOT EXISTS chars_p ON characters(project_id);
CREATE INDEX IF NOT EXISTS assets_p ON assets(project_id, type);
CREATE INDEX IF NOT EXISTS dialogue_p ON dialogue(project_id);
"""


class DB:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.con = sqlite3.connect(path, check_same_thread=False)
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.executescript(SCHEMA)
        self.con.commit()

    def q(self, sql, args=()):
        with self.lock:
            return self.con.execute(sql, args).fetchall()

    # ---- projects ----
    def list_projects(self):
        out = []
        for (data,) in self.q("SELECT data FROM projects ORDER BY updated DESC"):
            try:
                out.append(json.loads(data))
            except ValueError:
                pass
        return out

    def save_project(self, p, dialogue=None):
        pid = p["id"]
        now = time.time()
        with self.lock, self.con:
            c = self.con
            row = c.execute("SELECT created FROM projects WHERE id=?", (pid,)).fetchone()
            created = row[0] if row else now
            c.execute("INSERT OR REPLACE INTO projects(id,name,aspect,created,updated,data) VALUES(?,?,?,?,?,?)",
                      (pid, p.get("name"), p.get("aspect"), created, now, json.dumps(p, ensure_ascii=False)))
            c.execute("DELETE FROM scenes WHERE project_id=?", (pid,))
            for i, s in enumerate(p.get("scenes", [])):
                c.execute("INSERT OR REPLACE INTO scenes VALUES(?,?,?,?,?,?,?)",
                          (s.get("id"), pid, i, s.get("name"), s.get("bg"), s.get("script"),
                           json.dumps({k: v for k, v in s.items() if k != "script"}, ensure_ascii=False)))
            c.execute("DELETE FROM characters WHERE project_id=?", (pid,))
            for ch in p.get("chars", []):
                c.execute("INSERT OR REPLACE INTO characters VALUES(?,?,?,?,?,?)",
                          (ch.get("id"), pid, ch.get("name"), ch.get("kind"), ch.get("voice"),
                           json.dumps(ch, ensure_ascii=False)))
            c.execute("DELETE FROM assets WHERE project_id=?", (pid,))
            for a in p.get("assets", []):
                img = a.get("img") or {}
                c.execute("INSERT OR REPLACE INTO assets VALUES(?,?,?,?,?,?,?)",
                          (a.get("id"), pid, a.get("type", "other"), a.get("name"), img.get("id"),
                           a.get("created", now), json.dumps(a, ensure_ascii=False)))
            if dialogue is not None:
                c.execute("DELETE FROM dialogue WHERE project_id=?", (pid,))
                for i, d in enumerate(dialogue):
                    c.execute("INSERT INTO dialogue VALUES(?,?,?,?,?,?,?,?)",
                              (pid, d.get("scene_id"), i, d.get("start"), d.get("character"), d.get("text"),
                               d.get("speak"), d.get("voice")))

    def delete_project(self, pid):
        with self.lock, self.con:
            for t in ("projects", "scenes", "characters", "assets", "dialogue"):
                col = "id" if t == "projects" else "project_id"
                self.con.execute(f"DELETE FROM {t} WHERE {col}=?", (pid,))

    # ---- character library: kept until you delete it, shared by all projects ----
    def library(self):
        out = []
        for (data,) in self.q("SELECT data FROM library ORDER BY created"):
            try:
                out.append(json.loads(data))
            except ValueError:
                pass
        return out

    def save_library(self, ch):
        now = time.time()
        with self.lock, self.con:
            row = self.con.execute("SELECT created FROM library WHERE id=?", (ch["id"],)).fetchone()
            self.con.execute("INSERT OR REPLACE INTO library VALUES(?,?,?,?,?,?)",
                             (ch["id"], ch.get("name"), ch.get("kind"), row[0] if row else now, now,
                              json.dumps(ch, ensure_ascii=False)))

    def delete_library(self, cid):
        with self.lock, self.con:
            self.con.execute("DELETE FROM library WHERE id=?", (cid,))

    # ---- other records ----
    def add_sound(self, name, file):
        with self.lock, self.con:
            self.con.execute("INSERT OR REPLACE INTO sounds VALUES(?,?,?)", (name, file, time.time()))

    def remove_sound(self, name):
        with self.lock, self.con:
            self.con.execute("DELETE FROM sounds WHERE name=?", (name,))

    def add_clip(self, key, voice, text, file, seconds):
        with self.lock, self.con:
            self.con.execute("INSERT OR REPLACE INTO voice_clips VALUES(?,?,?,?,?,?)",
                             (key, voice, text, file, seconds, time.time()))

    def add_render(self, pid, name, video, audio, duration, clips, notes):
        with self.lock, self.con:
            self.con.execute("INSERT INTO renders(project_id,name,video_file,audio_file,duration,clips,notes,created) "
                             "VALUES(?,?,?,?,?,?,?,?)", (pid, name, video, audio, duration, clips,
                                                          json.dumps(notes, ensure_ascii=False), time.time()))

    def add_custom_voice(self, vid, name, file, language, seconds):
        with self.lock, self.con:
            self.con.execute("INSERT OR REPLACE INTO custom_voices VALUES(?,?,?,?,?,?,?)",
                             (vid, name, file, language, seconds, 1, time.time()))

    def custom_voices(self):
        rows = self.q("SELECT id,name,file,language,seconds FROM custom_voices ORDER BY created")
        return [dict(zip(("id", "name", "file", "language", "seconds"), r)) for r in rows]

    def custom_voice(self, vid):
        return next((v for v in self.custom_voices() if v["id"] == vid), None)

    def remove_custom_voice(self, vid):
        with self.lock, self.con:
            self.con.execute("DELETE FROM custom_voices WHERE id=?", (vid,))

    def renders(self, pid=None):
        rows = self.q("SELECT name,video_file,audio_file,duration,created FROM renders "
                      + ("WHERE project_id=? " if pid else "") + "ORDER BY created DESC LIMIT 50", (pid,) if pid else ())
        return [dict(zip(("name", "video", "audio", "duration", "created"), r)) for r in rows]

    # ---- first start: bring in projects saved as files by the earlier version ----
    def import_old_files(self, folder):
        if not os.path.isdir(folder):
            return 0
        files = [f for f in os.listdir(folder) if f.endswith(".json")]
        n = 0
        for f in files:
            try:
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    p = json.load(fh)
                assets = p.setdefault("assets", [])
                for bg in p.pop("bgs", None) or []:
                    assets.append({"id": bg.get("id"), "name": bg.get("name"), "type": "background", "img": bg.get("img")})
                p["bgs"] = []
                if p.get("id") and not self.q("SELECT 1 FROM projects WHERE id=?", (p["id"],)):
                    self.save_project(p)
                    n += 1
            except Exception:
                pass
        if files:
            backup = folder.rstrip("/\\") + "_old_backup"
            if not os.path.exists(backup):
                shutil.move(folder, backup)
        return n
