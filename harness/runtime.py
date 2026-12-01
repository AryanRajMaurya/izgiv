"""Scheduler and HTTP surface: webhook receiver, approval page, health."""
import html
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import comms, loop, store

STATE = {"started": time.time(), "runs": 0, "errors": 0}


def run_job(cfg, name):
    """Run one named background job."""
    if name == "poll":
        n = comms.poll(cfg)
        return "polled, %d new" % n
    if name == "think":
        n = loop.think(cfg)
        return "queued %d drafts" % n
    if name == "followups":
        drafts = store.due_followups()
        return "%d follow-ups due" % len(drafts)
    if name == "digest":
        conn = store.connect()
        msgs = conn.execute("SELECT COUNT(*) c FROM messages").fetchone()["c"]
        pend = conn.execute("SELECT COUNT(*) c FROM drafts WHERE status='pending'").fetchone()["c"]
        conn.close()
        return "digest: %d messages, %d pending drafts" % (msgs, pend)
    raise ValueError("unknown job: %s" % name)


def run_due(cfg):
    """Run every job whose next_run has passed. Returns list of (name, result)."""
    conn = store.connect()
    store.schedule_jobs()
    rows = conn.execute("SELECT * FROM jobs WHERE enabled=1 AND next_run<=?",
                        (store.now(),)).fetchall()
    out = []
    for j in rows:
        try:
            res = run_job(cfg, j["name"])
        except Exception as e:
            res = "error: %s" % str(e)[:200]
            STATE["errors"] += 1
        nxt = time.strftime("%Y-%m-%dT%H:%M:%S+00:00",
                            time.gmtime(time.time() + int(j["every_s"])))
        conn.execute("UPDATE jobs SET last_run=?, next_run=? WHERE id=?", (store.now(), nxt, j["id"]))
        conn.commit()
        store.log("job", "%s: %s" % (j["name"], res[:200]))
        out.append((j["name"], res))
        STATE["runs"] += 1
    conn.close()
    return out


def approve(cfg, draft_id):
    """Send one pending draft. Returns (ok, message)."""
    conn = store.connect()
    row = conn.execute("SELECT * FROM drafts WHERE id=?", (draft_id,)).fetchone()
    if not row or row["status"] != "pending":
        conn.close()
        return False, "no pending draft #%s" % draft_id
    msg = conn.execute("SELECT * FROM messages WHERE id=?", (row["message_id"],)).fetchone()
    if not msg:
        conn.close()
        return False, "source message missing"
    try:
        comms.send(cfg, msg["chat_id"], row["text"])
    except Exception as e:
        conn.close()
        return False, "send failed: %s" % str(e)[:200]
    conn.execute("UPDATE drafts SET status='sent', sent=? WHERE id=?", (store.now(), draft_id))
    conn.commit()
    conn.close()
    return True, "draft #%s sent to %s" % (draft_id, msg["chat_id"])


def serve(cfg):
    """Blocking HTTP server: /health, / (approval queue), /approve?id=, POST /hook."""
    conn = store.connect(shared=True)
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "harness/1.0"

        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            raw = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, json.dumps({
                    "ok": True, "uptime_s": int(time.time() - STATE["started"]),
                    "runs": STATE["runs"], "errors": STATE["errors"]}), "application/json")
                return
            if self.path.startswith("/approve?id="):
                try:
                    did = int(self.path.split("=", 1)[1])
                except ValueError:
                    self._send(400, "<p>bad id</p>")
                    return
                ok, msg = approve(cfg, did)
                self._send(200 if ok else 400, '<p>%s</p><p><a href="/">back to queue</a></p>'
                           % html.escape(msg))
                return
            rows = conn.execute("SELECT id,message_id,text,status FROM drafts "
                                "ORDER BY id DESC LIMIT 50").fetchall()
            items = []
            for r in rows:
                link = (' <a href="/approve?id=%s">send</a>' % r["id"]) if r["status"] == "pending" else ""
                items.append("<li>#%s [%s] %s%s</li>" % (r["id"], html.escape(r["status"]),
                                                         html.escape(r["text"][:200]), link))
            body = ("<meta name=viewport content='width=device-width'>"
                    "<h1>Outbound queue</h1><ul>%s</ul>" % ("".join(items) or "<li>empty</li>"))
            self._send(200, body)

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0) or 0)
            body = self.rfile.read(n).decode("utf-8", "replace") if n else ""
            if self.path not in ("/hook", "/webhook"):
                self._send(404, json.dumps({"error": "unknown path"}), "application/json")
                return
            store.log("webhook", body[:500])
            try:
                with lock:
                    comms.poll(cfg)
                    loop.think(cfg)
                self._send(200, json.dumps({"ok": True}), "application/json")
            except Exception as e:
                self._send(500, json.dumps({"ok": False, "error": str(e)[:200]}), "application/json")

        def log_message(self, *a):
            pass

    host = cfg.get("BIND", "127.0.0.1")
    port = int(cfg.get("WEBHOOK_PORT", 8765))
    srv = ThreadingHTTPServer((host, port), Handler)
    print("listening on http://%s:%d  (/health, /, /approve?id=N, POST /hook)" % (host, port))
    srv.serve_forever()


def daemon(cfg, tick=30):
    """Foreground scheduler loop: runs due jobs, then sleeps."""
    store.schedule_jobs()
    print("daemon started; jobs: poll/think/followups/digest")
    while True:
        for name, res in run_due(cfg):
            print("[%s] %s" % (name, res))
        time.sleep(tick)
