"""Scheduler, background subagent task worker, self-ping keeper, and HTTP console."""
import html
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import auth, comms, config as hconfig, loop, store

STATE = {
    "started": time.time(),
    "runs": 0,
    "errors": 0,
    "worker_active": False,
    "voice_proc_pid": None,
    "self_ping": {
        "enabled": False,
        "target": "",
        "interval_s": 600,
        "last_ts": "",
        "last_status": None,
        "last_ok": None,
        "pings": 0,
    },
}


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


def _self_ping_target(cfg):
    explicit = str(cfg.get("SELF_PING_URL") or "").strip()
    if explicit:
        return explicit
    render_url = str(cfg.get("RENDER_EXTERNAL_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
    if render_url:
        return render_url.rstrip("/") + "/health"
    return ""


def ping_now(cfg):
    """Execute one HTTP GET self-ping against the external health URL."""
    target = _self_ping_target(cfg)
    sp = STATE["self_ping"]
    sp["target"] = target
    if not target:
        return {"ok": False, "status": None, "error": "no SELF_PING_URL or RENDER_EXTERNAL_URL set"}
    req = urllib.request.Request(target, headers={"User-Agent": "izgiv-self-ping/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            sp["last_ts"] = store.now()
            sp["last_status"] = int(r.status)
            sp["last_ok"] = 200 <= r.status < 400
            sp["pings"] += 1
            store.log("self_ping", "%s -> %s" % (target, r.status))
            return {"ok": sp["last_ok"], "status": sp["last_status"], "target": target}
    except Exception as e:
        sp["last_ts"] = store.now()
        sp["last_status"] = 0
        sp["last_ok"] = False
        sp["pings"] += 1
        store.log("self_ping", "%s -> ERR %s" % (target, str(e)[:180]))
        return {"ok": False, "status": 0, "error": str(e)[:180], "target": target}


def _self_ping_loop(cfg, stop_event):
    interval = max(60, int(cfg.get("SELF_PING_INTERVAL_S") or 600))
    target = _self_ping_target(cfg)
    STATE["self_ping"]["interval_s"] = interval
    STATE["self_ping"]["target"] = target
    STATE["self_ping"]["enabled"] = bool(target)
    if not target:
        return
    # Slight initial delay so the HTTP listener is ready before first external ping
    if stop_event.wait(5):
        return
    while not stop_event.is_set():
        ping_now(cfg)
        if stop_event.wait(interval):
            break


def _background_guard(tool_name, args):
    try:
        from voice import policy
        return policy.tool_allowed(tool_name, mode="text")
    except Exception:
        return (tool_name not in ("shell", "browser", "screenshot", "send_message")), "blocked"


def _task_worker_loop(cfg, stop_event):
    STATE["worker_active"] = True
    while not stop_event.is_set():
        task = None
        try:
            task = store.claim_next_task()
        except Exception as e:
            STATE["errors"] += 1
            store.log("task.error", str(e)[:200])
        if not task:
            stop_event.wait(0.8)
            continue
        tid = task["id"]
        try:
            res = loop.run(
                cfg,
                task["goal"],
                max_steps=int(cfg.get("MAX_STEPS", 8)),
                guard=_background_guard,
            )
            status = "done" if not res.error else "failed"
            store.finish_task(
                tid,
                status=status,
                result=res.answer or "",
                trace=res.trace,
                error=res.error,
                provider=res.provider,
                steps=res.steps,
                tool_calls=res.tool_calls,
            )
            store.log("task." + status, "#%s (%s): %s" % (tid, task["title"], (res.answer or res.error or "")[:180]))
            STATE["runs"] += 1
        except Exception as e:
            store.finish_task(tid, status="failed", result="", trace=[], error=str(e)[:400])
            store.log("task.failed", "#%s exception: %s" % (tid, str(e)[:180]))
            STATE["errors"] += 1


def _maybe_start_voice_worker(cfg):
    url = str(cfg.get("LIVEKIT_URL") or "").strip()
    key = str(cfg.get("LIVEKIT_API_KEY") or "").strip()
    sec = str(cfg.get("LIVEKIT_API_SECRET") or "").strip()
    if not (url and key and sec):
        return None
    if importlib.util.find_spec("livekit.agents") is None:
        store.log("voice.boot", "skipped livekit worker: livekit-agents not installed")
        return None
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proc = subprocess.Popen(
        [sys.executable, os.path.join(root, "voice", "agent.py"), "start"],
        cwd=root,
        env=dict(os.environ),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    STATE["voice_proc_pid"] = proc.pid
    store.log("voice.boot", "started livekit worker pid=%s" % proc.pid)
    return proc


def _list_safe_files(cfg):
    from . import tools
    try:
        raw = tools.run("list_files", {"path": "."}, cfg)
        return [line for line in raw.splitlines() if line and line != "(empty)"]
    except Exception:
        return []


def serve(cfg, with_voice=False):
    """Blocking HTTP server: /health, dashboard UI, talk/queue APIs, webhooks."""
    from . import dashboard
    from voice import bridge, policy, prompts

    conn = store.connect(shared=True)
    lock = threading.Lock()
    guard = auth.AuthGuard(cfg)
    stop_event = threading.Event()
    pending_by_sess = {}

    if cfg.get("TASK_WORKER", "1") != "0":
        threading.Thread(target=_task_worker_loop, args=(cfg, stop_event), daemon=True).start()
    threading.Thread(target=_self_ping_loop, args=(cfg, stop_event), daemon=True).start()

    voice_proc = None
    if with_voice or cfg.get("WITH_VOICE") == "1":
        voice_proc = _maybe_start_voice_worker(cfg)

    port = int(cfg.get("PORT") or cfg.get("WEBHOOK_PORT") or 8765)
    host = cfg.get("BIND", "127.0.0.1")

    class Handler(BaseHTTPRequestHandler):
        server_version = "harness/1.0"

        def _send(self, code, body, ctype="text/html; charset=utf-8", extra_headers=None):
            raw = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _json(self, code, obj, extra_headers=None):
            self._send(code, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8", extra_headers)

        def _read_body(self):
            n = int(self.headers.get("Content-Length", 0) or 0)
            if n > 1_048_576:
                raise ValueError("request body too large")
            return self.rfile.read(n).decode("utf-8", "replace") if n else ""

        def _parsed(self):
            u = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(u.query)
            return u.path, {k: v[0] for k, v in qs.items()}

        def _is_secure_req(self):
            return self.headers.get("X-Forwarded-Proto", "").lower() == "https"

        def _check_auth(self, qs):
            tok = qs.get("token", "")
            return guard.is_authorized(self.headers, query_token=tok)

        def do_GET(self):
            path, qs = self._parsed()
            if path == "/health":
                self._json(200, {
                    "ok": True,
                    "uptime_s": int(time.time() - STATE["started"]),
                    "runs": STATE["runs"],
                    "errors": STATE["errors"],
                    "auth_enabled": guard.enabled,
                    "queue": store.task_counts(),
                    "self_ping": STATE["self_ping"],
                })
                return

            if not self._check_auth(qs):
                if path.startswith("/api/") or path.startswith("/approve"):
                    self._json(401, {"ok": False, "error": "unauthorized"})
                else:
                    self._send(200, dashboard.render_login_html())
                return

            if path == "/approve":
                try:
                    did = int(qs.get("id", ""))
                except ValueError:
                    self._send(400, "<p>bad id</p>")
                    return
                ok, msg = approve(cfg, did)
                self._send(200 if ok else 400, '<p>%s</p><p><a href="/">back to queue</a></p>' % html.escape(msg))
                return

            if path == "/api/state":
                chain = [p["name"] for p in hconfig.chain(cfg, "research")]
                self._json(200, {
                    "ok": True,
                    "uptime_s": int(time.time() - STATE["started"]),
                    "runs": STATE["runs"],
                    "errors": STATE["errors"],
                    "worker_active": STATE["worker_active"],
                    "models": chain,
                    "tasks": store.list_tasks(40),
                    "task_counts": store.task_counts(),
                    "drafts": store.list_drafts(40),
                    "jobs": store.list_jobs(),
                    "notes": store.list_notes_all(30),
                    "files": _list_safe_files(cfg),
                    "events": store.recent_events(40),
                    "self_ping": dict(STATE["self_ping"], target=_self_ping_target(cfg), enabled=bool(_self_ping_target(cfg))),
                    "render": {
                        "auth_enabled": guard.enabled,
                        "bind": host,
                        "port": port,
                        "db_path": store.DB,
                        "self_ping_target": _self_ping_target(cfg),
                        "livekit_configured": bool(cfg.get("LIVEKIT_URL") and cfg.get("LIVEKIT_API_KEY") and cfg.get("LIVEKIT_API_SECRET")),
                        "livekit_url": cfg.get("LIVEKIT_URL") or "",
                        "voice_worker_pid": STATE["voice_proc_pid"],
                        "voice_options": list(prompts.ALLOWED_VOICES),
                        "default_voice": prompts.DEFAULT_VOICE,
                    },
                })
                return

            if path == "/api/tasks":
                self._json(200, {"ok": True, "tasks": store.list_tasks(50), "counts": store.task_counts()})
                return

            self._send(200, dashboard.render_dashboard_html())

        def do_POST(self):
            path, qs = self._parsed()
            ip = self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.client_address[0]
            try:
                body = self._read_body()
            except ValueError as e:
                self._json(413, {"ok": False, "error": str(e)})
                return

            if path == "/login":
                if guard.rate_limited(ip):
                    self._send(429, dashboard.render_login_html("Too many failed attempts. Wait 60 seconds.", rate_limited=True))
                    return
                pw = ""
                if self.headers.get("Content-Type", "").startswith("application/json"):
                    try:
                        pw = json.loads(body or "{}").get("password", "")
                    except Exception:
                        pw = ""
                else:
                    pw = urllib.parse.parse_qs(body).get("password", [""])[0]
                if guard.verify_password(pw):
                    guard.clear_failures(ip)
                    tok = guard.issue_session("owner")
                    store.log("auth.login", "unlocked from %s" % ip)
                    self.send_response(303)
                    self.send_header("Location", "./")
                    self.send_header("Set-Cookie", guard.make_set_cookie(tok, secure=self._is_secure_req()))
                    self.end_headers()
                    return
                guard.record_failure(ip)
                store.log("auth.fail", "bad password from %s" % ip)
                self._send(401, dashboard.render_login_html("Invalid password."))
                return

            if path == "/logout":
                self._json(200, {"ok": True}, extra_headers={"Set-Cookie": guard.make_clear_cookie()})
                return

            if not self._check_auth(qs):
                self._json(401, {"ok": False, "error": "unauthorized"})
                return

            if path in ("/hook", "/webhook"):
                store.log("webhook", body[:500])
                try:
                    with lock:
                        comms.poll(cfg)
                        loop.think(cfg)
                    self._json(200, {"ok": True})
                except Exception as e:
                    self._json(500, {"ok": False, "error": str(e)[:200]})
                return

            try:
                payload = json.loads(body) if body else {}
            except Exception:
                self._json(400, {"ok": False, "error": "invalid json"})
                return

            if path == "/api/turn":
                utterance = str(payload.get("text") or "").strip()
                preset_id = str(payload.get("preset") or "izgiv")
                sess_key = guard.cookie_from_headers(self.headers) or ip
                prev_pending = pending_by_sess.pop(sess_key, None)
                try:
                    res = bridge.turn(cfg, utterance, mode="voice", speaker=ip,
                                      preset_id=preset_id, pending=prev_pending)
                    if res.needs_confirmation:
                        pending_by_sess[sess_key] = policy.PendingAction(res.needs_confirmation, res.pending_args)
                    self._json(200, res.as_dict())
                except Exception as e:
                    self._json(500, {"ok": False, "error": str(e)[:200]})
                return

            if path == "/api/tasks":
                goal = str(payload.get("goal") or "").strip()
                title = str(payload.get("title") or "").strip() or goal[:60]
                source = str(payload.get("source") or "dashboard")[:32]
                if not goal:
                    self._json(400, {"ok": False, "error": "goal required"})
                    return
                tid = store.enqueue_task(title, goal, source=source)
                store.log("task.queued", "#%s (%s)" % (tid, title[:120]))
                self._json(200, {"ok": True, "id": tid, "status": "queued"})
                return

            if path == "/api/tasks/cancel":
                tid = int(payload.get("id") or 0)
                ok = store.cancel_task(tid)
                self._json(200 if ok else 400, {"ok": ok})
                return

            if path == "/api/drafts/approve":
                did = int(payload.get("id") or 0)
                ok, msg = approve(cfg, did)
                self._json(200 if ok else 400, {"ok": ok, "message": msg})
                return

            if path == "/api/drafts/dismiss":
                did = int(payload.get("id") or 0)
                ok = store.dismiss_draft(did)
                self._json(200 if ok else 400, {"ok": ok})
                return

            if path == "/api/jobs/run":
                name = str(payload.get("name") or "").strip()
                try:
                    res = run_job(cfg, name)
                    store.log("job", "%s: %s" % (name, res[:200]))
                    self._json(200, {"ok": True, "result": res})
                except Exception as e:
                    self._json(400, {"ok": False, "error": str(e)[:200]})
                return

            if path == "/api/notes":
                txt = str(payload.get("text") or "").strip()
                if not txt:
                    self._json(400, {"ok": False, "error": "text required"})
                    return
                store.add_note(txt)
                self._json(200, {"ok": True})
                return

            if path == "/api/ping":
                self._json(200, ping_now(cfg))
                return

            if path == "/api/voice/token":
                lk_url = cfg.get("LIVEKIT_URL") or ""
                lk_key = cfg.get("LIVEKIT_API_KEY") or ""
                lk_sec = cfg.get("LIVEKIT_API_SECRET") or ""
                if not (lk_url and lk_key and lk_sec):
                    self._json(200, {"ok": True, "configured": False})
                    return
                from voice import token as lk_token
                room = str(payload.get("room") or "izgiv-live")[:64]
                try:
                    preset = prompts.resolve_preset(str(payload.get("preset") or prompts.DEFAULT_PRESET))
                except ValueError:
                    preset = prompts.DEFAULT_PRESET
                try:
                    voice_name = prompts.resolve_voice(str(payload.get("voice") or prompts.DEFAULT_VOICE))
                except ValueError:
                    voice_name = prompts.DEFAULT_VOICE
                tok = lk_token.create_access_token(
                    lk_key, lk_sec, identity="owner-" + str(int(time.time())),
                    room=room, metadata={"preset": preset, "speaker": "owner", "voice": voice_name},
                )
                self._json(200, {
                    "ok": True,
                    "configured": True,
                    "url": lk_url,
                    "room": room,
                    "token": tok,
                    "preset": preset,
                    "voice": voice_name,
                })
                return

            self._json(404, {"error": "unknown path"})

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer((host, port), Handler)
    print("listening on http://%s:%d  (/health, /, /api/state, /api/turn, /api/tasks, POST /hook)" % (host, port))
    try:
        srv.serve_forever()
    finally:
        stop_event.set()
        if voice_proc and voice_proc.poll() is None:
            voice_proc.terminate()


def daemon(cfg, tick=30):
    """Foreground scheduler loop: runs due jobs, then sleeps."""
    store.schedule_jobs()
    print("daemon started; jobs: poll/think/followups/digest")
    while True:
        for name, res in run_due(cfg):
            print("[%s] %s" % (name, res))
        time.sleep(tick)
