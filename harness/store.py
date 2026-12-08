"""SQLite store: messages, drafts, follow-ups, notes, reports, jobs, events."""
import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

# IZGIV_DB overrides the database path for the same reason IZGIV_ENV does:
# an integration test needs a throwaway database, and pointing at one must not
# mean copying the source tree per test.
DB = os.environ.get("IZGIV_DB") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages(
  id TEXT PRIMARY KEY, channel TEXT, chat_id TEXT, sender TEXT,
  text TEXT, ts TEXT, handled INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS drafts(
  id INTEGER PRIMARY KEY AUTOINCREMENT, message_id TEXT, text TEXT,
  status TEXT DEFAULT 'pending', created TEXT, sent TEXT);
CREATE TABLE IF NOT EXISTS followups(
  id INTEGER PRIMARY KEY AUTOINCREMENT, message_id TEXT, due TEXT,
  text TEXT, status TEXT DEFAULT 'pending');
CREATE TABLE IF NOT EXISTS notes(ts TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS reports(ts TEXT, title TEXT, path TEXT);
CREATE TABLE IF NOT EXISTS jobs(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, every_s TEXT,
  last_run TEXT, next_run TEXT, payload TEXT, enabled INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, kind TEXT, detail TEXT);
CREATE INDEX IF NOT EXISTS idx_messages_handled ON messages(handled);
CREATE INDEX IF NOT EXISTS idx_events_kind ON events(kind);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path=None, shared=False):
    c = sqlite3.connect(path or DB, check_same_thread=not shared)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def log(kind, detail, path=None):
    c = connect(path)
    c.execute("INSERT INTO events(ts,kind,detail) VALUES(?,?,?)", (now(), kind, str(detail)[:1000]))
    c.commit()
    c.close()


def add_note(text, path=None):
    c = connect(path)
    c.execute("INSERT INTO notes VALUES(?,?)", (now(), str(text)[:4000]))
    c.commit()
    c.close()


def search_notes(query, path=None):
    c = connect(path)
    like = "%" + query.replace("%", "") + "%"
    rows = c.execute("SELECT ts,text FROM notes WHERE text LIKE ? ORDER BY rowid DESC LIMIT 30",
                     (like,)).fetchall()
    c.close()
    return [(r["ts"], r["text"]) for r in rows]


def add_report(title, body, path=None):
    from . import config, tools
    # Reports used to land next to .env, outside FILE_ROOT, from attacker-
    # influenced content. Keep them inside the jail like every other write.
    if path is None:
        slug0 = "".join(ch if ch.isalnum() else "-" for ch in title.lower()).strip("-")[:60] or "report"
        dest = tools._resolve(config.load(), "reports/" + slug0 + ".md",
                              create_parents=True)
    else:
        outdir = os.path.join(os.path.dirname(path), "reports")
        os.makedirs(outdir, exist_ok=True)
        slug = "".join(ch if ch.isalnum() else "-" for ch in title.lower()).strip("-")[:60] or "report"
        dest = os.path.join(outdir, slug + ".md")
    with open(dest, "w") as fh:
        fh.write("# %s\n\n%s\n" % (title, body))
    c = connect(path)
    c.execute("INSERT OR REPLACE INTO reports VALUES(?,?,?)", (now(), title, dest))
    c.commit()
    c.close()
    return "report saved: " + dest


def known_message(mid, path=None):
    c = connect(path)
    row = c.execute("SELECT id FROM messages WHERE id=?", (mid,)).fetchone()
    c.close()
    return row["id"] if row else None


def add_draft(mid, text, path=None):
    c = connect(path)
    # one live draft per message: never pile up duplicates for the same thread
    existing = c.execute("SELECT id FROM drafts WHERE message_id=? AND status='pending'",
                         (mid,)).fetchone()
    if existing:
        c.close()
        return existing["id"]
    cur = c.execute("INSERT INTO drafts(message_id,text,status,created) VALUES(?,?,'pending',?)",
                    (mid, str(text)[:4000], now()))
    c.commit()
    did = cur.lastrowid
    c.close()
    return did


def add_followup(mid, text, hours=48, path=None):
    due = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat(timespec="seconds")
    c = connect(path)
    c.execute("INSERT INTO followups(message_id,due,text) VALUES(?,?,?)", (mid, due, str(text)[:2000]))
    c.commit()
    c.close()
    return "follow-up for %s due %s" % (mid, due)


def pending_drafts(path=None):
    c = connect(path)
    rows = c.execute("SELECT * FROM drafts WHERE status='pending' ORDER BY id").fetchall()
    c.close()
    return [dict(r) for r in rows]


def due_followups(path=None):
    c = connect(path)
    rows = c.execute("SELECT * FROM followups WHERE status='pending' AND due<=? ORDER BY due",
                     (now(),)).fetchall()
    c.close()
    return [dict(r) for r in rows]


def schedule_jobs(path=None):
    """Register the recurring jobs the daemon should run."""
    jobs = {
        "poll": (300, "poll inboxes"),
        "think": (300, "draft replies for new messages"),
        "followups": (3600, "queue due follow-ups"),
        "digest": (86400, "daily summary"),
    }
    c = connect(path)
    for name, (every, payload) in jobs.items():
        c.execute("INSERT OR IGNORE INTO jobs(name,every_s,next_run,payload) VALUES(?,?,?,?)",
                  (name, str(every), now(), payload))
    c.commit()
    c.close()
    return jobs
