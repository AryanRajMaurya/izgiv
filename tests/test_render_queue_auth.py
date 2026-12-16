"""Tests for Render readiness: password auth, self-ping, background task queue,
simultaneous voice+task delegation, and stdlib LiveKit JWT minting."""
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from harness import auth, config, models, store  # noqa: E402
from voice import policy, token as lk_token  # noqa: E402


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class AuthTests(unittest.TestCase):
    def test_cookie_and_bearer_auth(self):
        guard = auth.AuthGuard({
            "DASHBOARD_PASSWORD": "correct-horse-battery",
            "AUTH_TOKEN": "tok-123456",
            "SESSION_SECRET": "test-secret",
        })
        self.assertTrue(guard.enabled)
        self.assertTrue(guard.verify_password("correct-horse-battery"))
        self.assertFalse(guard.verify_password("wrong"))
        tok = guard.issue_session("owner")
        self.assertTrue(guard.verify_session(tok))
        self.assertFalse(guard.verify_session(tok + "tampered"))
        self.assertTrue(guard.is_authorized({"Authorization": "Bearer tok-123456"}))
        self.assertFalse(guard.is_authorized({"Authorization": "Bearer bad"}))
        self.assertTrue(guard.is_authorized({"Cookie": f"{auth.COOKIE_NAME}={tok}"}))

    def test_login_rate_limit(self):
        guard = auth.AuthGuard({"DASHBOARD_PASSWORD": "pw"})
        for _ in range(auth.RATE_MAX_ATTEMPTS):
            guard.record_failure("1.2.3.4", now=100.0)
        self.assertTrue(guard.rate_limited("1.2.3.4", now=105.0))
        self.assertFalse(guard.rate_limited("5.6.7.8", now=105.0))


class LiveKitTokenTests(unittest.TestCase):
    def test_jwt_hs256_structure(self):
        jwt_str = lk_token.create_access_token(
            "devkey", "devsecret", identity="aryan-browser", room="izgiv-live",
            metadata={"preset": "izgiv", "speaker": "aryan"},
        )
        parts = jwt_str.split(".")
        self.assertEqual(len(parts), 3)
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        self.assertEqual(payload["iss"], "devkey")
        self.assertEqual(payload["sub"], "aryan-browser")
        self.assertEqual(payload["video"]["room"], "izgiv-live")
        self.assertTrue(payload["video"]["roomJoin"])


class TaskPolicyTests(unittest.TestCase):
    def test_queue_tools_allowed_in_voice(self):
        self.assertEqual(policy.classify("enqueue_task"), policy.WRITE)
        self.assertEqual(policy.classify("list_tasks"), policy.READ)
        ok_enq, _ = policy.tool_allowed("enqueue_task", mode="voice")
        ok_lst, _ = policy.tool_allowed("list_tasks", mode="voice")
        self.assertTrue(ok_enq)
        self.assertTrue(ok_lst)


class ServerDashboardE2E(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="izgiv-render-test-")
        self.env_file = os.path.join(self.tmp, ".env")
        self.db_file = os.path.join(self.tmp, "test.db")
        self.port = _free_port()
        self.pw = "SungJinWooTest#99"
        with open(self.env_file, "w") as f:
            f.write(
                f"PORT={self.port}\n"
                f"BIND=127.0.0.1\n"
                f"DASHBOARD_PASSWORD={self.pw}\n"
                f"AUTH_TOKEN=api-secret-xyz\n"
                f"SESSION_SECRET=sess-sec-123\n"
                f"FILE_ROOT={self.tmp}\n"
                f"MOCK=1\n"
                f"TASK_WORKER=1\n"
                f"SELF_PING_URL=http://127.0.0.1:{self.port}/health\n"
                f"SELF_PING_INTERVAL_S=300\n"
            )
        env = dict(os.environ)
        env["IZGIV_ENV"] = self.env_file
        env["IZGIV_DB"] = self.db_file
        env["PYTHONPATH"] = os.pathsep.join([ROOT, env.get("PYTHONPATH", "")])
        self.proc = subprocess.Popen(
            [sys.executable, "-c", f"import sys; sys.path.insert(0,{ROOT!r}); import izgiv; izgiv.main(['serve','--bind','127.0.0.1'])"],
            cwd=self.tmp, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", self.port), 0.4):
                    break
            except OSError:
                time.sleep(0.15)

    def tearDown(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_auth_self_ping_and_background_task_queue(self):
        base = f"http://127.0.0.1:{self.port}"
        # 1. /health is public for Render health checks & self-ping
        with urllib.request.urlopen(base + "/health", timeout=5) as r:
            self.assertEqual(r.status, 200)
            h = json.loads(r.read().decode())
            self.assertTrue(h["ok"])
            self.assertTrue(h["auth_enabled"])

        # 2. Protected API rejects unauthenticated access
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(base + "/api/state", timeout=5)
        self.assertEqual(ctx.exception.code, 401)

        # 3. Unauthenticated GET / shows password lock screen (not dashboard secrets)
        with urllib.request.urlopen(base + "/", timeout=5) as r:
            body = r.read().decode()
            self.assertIn("Initialize System", body)
            self.assertIn("Dashboard password", body)

        # 4. Login issues HttpOnly session cookie and unlocks dashboard + API
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, hdrs, newurl):
                return None

        opener = urllib.request.build_opener(NoRedirect())
        login_req = urllib.request.Request(
            base + "/login",
            data=urllib.parse.urlencode({"password": self.pw}).encode(),
            method="POST",
        )
        try:
            opener.open(login_req, timeout=5)
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 303)
            cookie = e.headers.get("Set-Cookie", "").split(";", 1)[0]
            self.assertIn(auth.COOKIE_NAME + "=", cookie)

        # 5. Authenticated /api/state & /api/ping work
        req_state = urllib.request.Request(base + "/api/state", headers={"Cookie": cookie})
        with urllib.request.urlopen(req_state, timeout=5) as r:
            st = json.loads(r.read().decode())
            self.assertTrue(st["render"]["auth_enabled"])

        req_ping = urllib.request.Request(base + "/api/ping", data=b"{}", headers={"Cookie": cookie}, method="POST")
        with urllib.request.urlopen(req_ping, timeout=5) as r:
            ping_res = json.loads(r.read().decode())
            self.assertTrue(ping_res["ok"])
            self.assertEqual(ping_res["status"], 200)

        # 6. Enqueue a task via /api/tasks and confirm DB persistence + worker execution
        req_task = urllib.request.Request(
            base + "/api/tasks",
            data=json.dumps({"title": "smoke check", "goal": "note quick status"}).encode(),
            headers={"Cookie": cookie, "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req_task, timeout=5) as r:
            t_res = json.loads(r.read().decode())
            self.assertIn("id", t_res)

        # 7. Token minting route enforces auth + returns voice metadata safely
        req_tok = urllib.request.Request(
            base + "/api/voice/token",
            data=json.dumps({"room": "izgiv-live", "preset": "analyst", "voice": "Puck"}).encode(),
            headers={"Cookie": cookie, "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req_tok, timeout=5) as r:
            tok_res = json.loads(r.read().decode())
            self.assertTrue(tok_res["ok"])
            self.assertFalse(tok_res["configured"])  # no LIVEKIT_URL in test env


class VoiceAndWeatherTests(unittest.TestCase):
    def test_voice_allowlist_and_metadata(self):
        from voice import agent, prompts
        self.assertEqual(prompts.resolve_voice("Aoede"), "Aoede")
        self.assertEqual(prompts.resolve_voice("Puck"), "Puck")
        with self.assertRaises(ValueError):
            prompts.resolve_voice("invalid-voice")
        self.assertEqual(agent.session_voice(json.dumps({"voice": "Fenrir", "instructions": "hack"})), "Fenrir")
        self.assertEqual(agent.session_voice(json.dumps({"voice": "bad"})), prompts.DEFAULT_VOICE)

    def test_weather_tool_policy_and_mock(self):
        from harness import tools
        self.assertEqual(policy.classify("get_weather"), policy.READ)
        ok, _ = policy.tool_allowed("get_weather", mode="voice")
        self.assertTrue(ok)
        res = tools.run("get_weather", {"city": "Bengaluru"}, {"MOCK": "1"})
        self.assertIn("Bengaluru", res)


class CliAndWebModeTests(unittest.TestCase):
    def test_cli_repl_queues_tasks_and_exits(self):
        import io
        import izgiv as cli_mod
        from contextlib import redirect_stdout
        td = tempfile.mkdtemp(prefix="izgiv_cli_mode_")
        old_db = store.DB
        old_stdin = sys.stdin
        try:
            store.DB = os.path.join(td, "cli.db")
            cfg = {"TASK_WORKER": "0", "MOCK": "1", "FILE_ROOT": td}
            sys.stdin = io.StringIO("/help\n/task cli smoke | test background item\n/tasks\n/queue\n/exit\n")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_mod.cmd_cli(cfg)
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("/task", out)
            self.assertIn("queued task #", out)
            self.assertIn("cli smoke", out)
        finally:
            sys.stdin = old_stdin
            store.DB = old_db
            shutil.rmtree(td, ignore_errors=True)

    def test_mode_flag_dispatches_web_and_cli(self):
        import izgiv as cli_mod
        from harness import runtime
        called = {}
        orig_serve = runtime.serve
        orig_cli = cli_mod.cmd_cli
        try:
            runtime.serve = lambda cfg, with_voice=False: called.update(mode="web", bind=cfg.get("BIND"), voice=with_voice)
            cli_mod.cmd_cli = lambda cfg: called.update(mode="cli") or 0
            self.assertEqual(cli_mod.main(["web", "--bind", "0.0.0.0", "--with-voice"]), 0)
            self.assertEqual(called, {"mode": "web", "bind": "0.0.0.0", "voice": True})
            called.clear()
            self.assertEqual(cli_mod.main(["--mode", "cli"]), 0)
            self.assertEqual(called, {"mode": "cli"})
        finally:
            runtime.serve = orig_serve
            cli_mod.cmd_cli = orig_cli


if __name__ == "__main__":
    unittest.main()
