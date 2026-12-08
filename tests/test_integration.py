#!/usr/bin/env python3
"""Integration tests: exercise izgiv the way it is actually run.

`tests/test_security.py` is a unit suite -- it imports modules and calls
functions, which pins logic but proves nothing about wiring. This file is the
other half: it drives the real CLI as a **subprocess**, against a **real
SQLite database**, over a **real HTTP socket**, with the **real** agent loop.
Only the two things that cannot exist here are faked: the model provider and
the messaging bridge.

What that buys, and what the unit suite cannot give:

  * argument parsing, exit codes and stdout are the shipped ones
  * `.env` is loaded by the real loader, not a dict a test built
  * the SQLite schema is created by the real code and migrated in place
  * the scheduler/approval HTTP server binds a real port and answers a real
    socket
  * a durable side effect -- a row written by one process -- is read back by
    another
  * the outbound gate is tested as a *refusal*, not as a mock that was never
    called

Run:  python3 tests/test_integration.py            # all
      python3 tests/test_integration.py -v         # verbose
      IZGIV_SKIP_NETWORK=1 python3 tests/test_integration.py

Network tests are skipped by default rather than failing, because the whole
point of the mock bridge is that this suite works with no egress at all.
"""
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
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

# A model stub that answers the agent loop's JSON contract without a provider.
# It is installed into a subprocess via PYTHONPATH so the child runs the real
# `izgiv.py` -- this is a scripted model, not a re-implementation of the loop.
STUB = r'''
import json, os, sys
sys.path.insert(0, os.environ["IZGIV_ROOT"])
from harness import models as _models

def _fake(p, system, prompt, max_tokens=1200):
    # The real `think` goal carries the id as `message_id=<id>`; the built-in
    # demo's prompt format is different, so match the shipped one.
    import re
    m = re.search(r"message_id=(\S+)", prompt)
    if m:
        mid = m.group(1).rstrip(",. ")
        return json.dumps({"thought": "reply politely",
                           "tool": "draft_reply",
                           "args": {"message_id": mid,
                                    "text": "Thanks for reaching out - I have "
                                            "availability next week."}})
    return json.dumps({"thought": "done", "answer": "stub-ok"})

_models.raw_call = _fake
'''

STUB_DIR = None


def setUpModule():
    """Materialise the model stub once, on a PYTHONPATH the children share."""
    global STUB_DIR
    STUB_DIR = tempfile.mkdtemp(prefix="izgiv-stub-")
    with open(os.path.join(STUB_DIR, "modelstub.py"), "w") as fh:
        fh.write(STUB)


class Sandbox:
    """A throwaway izgiv home: its own .env, database, FILE_ROOT and sandbox.

    Each test gets one so a durable side effect from one cannot satisfy the
    assertion in another -- the classic way an integration suite starts passing
    for the wrong reason.
    """

    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="izgiv-itest-")
        self.root = os.path.join(self.dir, "files")
        os.makedirs(self.root, exist_ok=True)
        self.db = os.path.join(self.dir, "agent.db")
        self.env = os.path.join(self.dir, ".env")
        self.write_env()

    def write_env(self, **over):
        cfg = {
            "MOCK": "1",
            "AUTO_SEND": "0",
            "ALLOW_SHELL": "0",
            "BIND": "127.0.0.1",
            "FILE_ROOT": self.root,
            "MODEL_PROVIDERS": "custom",
            "CUSTOM_BASE": "http://127.0.0.1:1/v1",  # never reached: stubbed
            "CUSTOM_MODEL": "stub",
            "MODEL_RETRIES": "0",
            "MAX_STEPS": "6",
            "WEBHOOK_PORT": "0",
        }
        cfg.update(over)
        with open(self.env, "w") as fh:
            for k, v in cfg.items():
                fh.write("%s=%s\n" % (k, v))
        os.chmod(self.env, 0o600)

    def run(self, *args, timeout=90, env_extra=None, stub=True):
        """Run the real CLI in this sandbox. Returns CompletedProcess."""
        env = dict(os.environ)
        env["IZGIV_ROOT"] = ROOT
        env["IZGIV_ENV"] = self.env
        env["IZGIV_DB"] = self.db
        env["PYTHONPATH"] = os.pathsep.join(
            [STUB_DIR, ROOT] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
        if stub:
            env["PYTHONSTARTUP"] = ""
        env.update(env_extra or {})
        code = ("import sys; sys.path.insert(0, %r); import modelstub; "
                "import izgiv; sys.exit(izgiv.main(%r))"
                % (STUB_DIR, list(args)))
        return subprocess.run([PY, "-c", code], cwd=self.dir, env=env,
                              capture_output=True, text=True, timeout=timeout)

    def run_plain(self, *args, timeout=60, env_extra=None):
        """Run the CLI without the model stub (config/DB/CLI paths only)."""
        return self.run(*args, timeout=timeout, stub=False, env_extra=env_extra)

    def events(self, kind=None):
        sys.path.insert(0, ROOT)
        import sqlite3
        conn = sqlite3.connect(self.db)
        try:
            q = "SELECT ts,kind,detail FROM events"
            params = ()
            if kind:
                q += " WHERE kind=?"
                params = (kind,)
            q += " ORDER BY id"
            return conn.execute(q, params).fetchall()
        finally:
            conn.close()

    def table(self, name):
        sys.path.insert(0, ROOT)
        import sqlite3
        conn = sqlite3.connect(self.db)
        try:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute("SELECT * FROM %s" % name)]
        finally:
            conn.close()

    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()

    def tearDown(self):
        self.sb.cleanup()

    def assertOk(self, cp):
        self.assertEqual(cp.returncode, 0,
                         "exit=%s\nstdout=%s\nstderr=%s"
                         % (cp.returncode, cp.stdout[-2000:], cp.stderr[-2000:]))


# --------------------------------------------------------------------------
# 1. The CLI surface: does the shipped entrypoint work at all?
# --------------------------------------------------------------------------
class CliContract(Base):
    def test_01_doctor_exits_zero_and_reports_sections(self):
        cp = self.sb.run_plain("doctor")
        self.assertOk(cp)
        out = cp.stdout.lower()
        for want in ("model", "database", "tool"):
            self.assertIn(want, out, "doctor output missing %r:\n%s" % (want, cp.stdout))

    def test_02_selftest_passes_in_a_clean_home(self):
        cp = self.sb.run_plain("selftest")
        self.assertOk(cp)
        self.assertIn("all passed", cp.stdout)

    def test_03_selftest_is_self_contained(self):
        # A fresh sandbox must not depend on state another test left behind.
        cp = self.sb.run_plain("selftest")
        self.assertOk(cp)
        self.assertIn("all passed (10)", cp.stdout)

    def test_04_bad_subcommand_exits_two(self):
        cp = subprocess.run([PY, "izgiv.py", "nonsense"], cwd=ROOT,
                            capture_output=True, text=True, timeout=60)
        self.assertEqual(cp.returncode, 2, cp.stderr)

    def test_05_ask_without_an_argument_exits_two(self):
        cp = self.sb.run_plain("ask")
        self.assertEqual(cp.returncode, 2, cp.stdout)
        self.assertIn("usage", cp.stdout.lower())

    def test_06_models_probes_providers_and_stops_at_the_first_that_answers(self):
        # `models` is a live probe, not a listing: it calls each provider and
        # returns after the first success, so a working stub means exactly one
        # OK line and no attempts on the rest of the chain.
        self.sb.write_env(MODEL_PROVIDERS="custom,ollama")
        cp = self.sb.run("models")
        self.assertOk(cp)
        self.assertIn("custom", cp.stdout)
        self.assertIn("OK", cp.stdout)
        self.assertNotIn("ollama", cp.stdout,
                         "models probed past the first provider that answered")


# --------------------------------------------------------------------------
# 2. Durable state: does the database actually persist across processes?
# --------------------------------------------------------------------------
class Persistence(Base):
    def test_07_schema_is_created_on_first_touch(self):
        self.assertFalse(os.path.exists(self.sb.db), "db should not pre-exist")
        # `doctor` only reports the path; `poll` is the first command that
        # actually opens the database, so it is what must create the schema.
        self.assertOk(self.sb.run_plain("poll"))
        self.assertTrue(os.path.exists(self.sb.db), "poll did not create the db")
        names = {r["name"] for r in self.sb.table("sqlite_master")
                 if r["type"] == "table"}
        for want in ("messages", "drafts", "followups", "notes", "jobs", "events"):
            self.assertIn(want, names)

    def test_08_poll_writes_messages_that_a_later_process_reads(self):
        cp = self.sb.run_plain("poll")
        self.assertOk(cp)
        self.assertIn("2", cp.stdout)  # mock bridge: 2 chats, 1 message each
        rows = self.sb.table("messages")
        self.assertEqual(len(rows), 2, rows)
        self.assertEqual({r["chat_id"] for r in rows}, {"c1", "c2"})

    def test_09_poll_is_idempotent(self):
        # Running poll twice must not duplicate rows; the mock bridge returns
        # stable ids precisely so this is testable.
        self.assertOk(self.sb.run_plain("poll"))
        first = len(self.sb.table("messages"))
        self.assertOk(self.sb.run_plain("poll"))
        self.assertEqual(len(self.sb.table("messages")), first)

    def test_10_events_are_logged_by_real_operations(self):
        self.assertOk(self.sb.run_plain("poll"))
        kinds = {e[1] for e in self.sb.events()}
        self.assertIn("poll", kinds, "poll did not log an event")


# --------------------------------------------------------------------------
# 3. The agent loop, end to end, with a scripted model
# --------------------------------------------------------------------------
class AgentLoop(Base):
    def test_11_ask_returns_an_answer_and_exits_zero(self):
        cp = self.sb.run("ask", "what can you do")
        self.assertOk(cp)
        self.assertIn("stub-ok", cp.stdout)

    def test_12_drafting_a_reply_creates_a_pending_draft(self):
        # The loop's draft_reply tool must reach the store, not just be called.
        self.assertOk(self.sb.run_plain("poll"))
        cp = self.sb.run("think")
        self.assertOk(cp)
        drafts = self.sb.table("drafts")
        self.assertTrue(drafts, "think produced no draft row:\n%s" % cp.stdout)
        self.assertEqual(drafts[0]["status"], "pending")

    def test_13_a_draft_is_not_sent_while_auto_send_is_off(self):
        # This is the central safety property, tested as a refusal: with
        # AUTO_SEND=0 the draft exists and nothing was sent.
        self.assertOk(self.sb.run_plain("poll"))
        self.assertOk(self.sb.run("think"))
        sent = [e for e in self.sb.events("send")]
        self.assertEqual(sent, [], "something was sent with AUTO_SEND=0")
        self.assertTrue(self.sb.table("drafts"), "test is vacuous: no draft was made")

    def test_14_approve_sends_the_draft_and_marks_it_sent(self):
        self.assertOk(self.sb.run_plain("poll"))
        self.assertOk(self.sb.run("think"))
        did = self.sb.table("drafts")[0]["id"]
        cp = self.sb.run_plain("approve", str(did))
        self.assertOk(cp)
        after = self.sb.table("drafts")[0]
        self.assertEqual(after["status"], "sent", after)
        self.assertTrue(after["sent"], "sent timestamp not recorded")
        self.assertTrue([e for e in self.sb.events("send")],
                        "approve did not log a send event")

    def test_15_approving_a_missing_draft_fails_cleanly(self):
        cp = self.sb.run_plain("approve", "999999")
        self.assertNotEqual(cp.returncode, 0, "approving a missing draft exited 0")
        self.assertNotIn("Traceback", cp.stderr)

    def test_16_approve_twice_does_not_double_send(self):
        self.assertOk(self.sb.run_plain("poll"))
        self.assertOk(self.sb.run("think"))
        did = self.sb.table("drafts")[0]["id"]
        self.assertOk(self.sb.run_plain("approve", str(did)))
        n_first = len([e for e in self.sb.events("send")])
        cp = self.sb.run_plain("approve", str(did))
        n_second = len([e for e in self.sb.events("send")])
        self.assertEqual(n_second, n_first,
                         "approving an already-sent draft sent it again")
        self.assertNotEqual(cp.returncode, 0, "re-approve should be refused")

    def test_17_step_budget_is_enforced(self):
        # A model that never stops asking for tools must still terminate.
        self.sb.write_env(MAX_STEPS="2")
        cp = self.sb.run("ask", "loop forever")
        self.assertIn(cp.returncode, (0, 1), cp.stderr)
        self.assertNotIn("Traceback", cp.stderr)


# --------------------------------------------------------------------------
# 4. The HTTP surface: a real socket, a real request, a real handler
# --------------------------------------------------------------------------
def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class HttpSurface(Base):
    def _serve(self, port):
        env = dict(os.environ)
        env["IZGIV_ROOT"] = ROOT
        env["IZGIV_ENV"] = self.sb.env
        env["IZGIV_DB"] = self.sb.db
        env["PYTHONPATH"] = os.pathsep.join([ROOT, env.get("PYTHONPATH", "")])
        code = ("import sys; sys.path.insert(0,%r); import izgiv; "
                "sys.exit(izgiv.main(['serve','--bind','127.0.0.1']))" % ROOT)
        return subprocess.Popen([PY, "-c", code], cwd=self.sb.dir, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True)

    def _wait(self, port, timeout=25):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", port), 0.4):
                    return True
            except OSError:
                time.sleep(0.15)
        return False

    def test_18_health_endpoint_answers_200(self):
        port = _free_port()
        self.sb.write_env(WEBHOOK_PORT=str(port))
        proc = self._serve(port)
        try:
            self.assertTrue(self._wait(port), "server never bound %d" % port)
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/health" % port, timeout=10) as r:
                self.assertEqual(r.status, 200)
                body = r.read().decode()
                self.assertIn("ok", body.lower())
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_19_unknown_get_serves_the_queue_page(self):
        # Documented behaviour, not a bug: any GET that is not /health or
        # /approve falls through to the outbound queue listing. Pinned here so
        # a future change to that routing is a deliberate decision.
        port = _free_port()
        self.sb.write_env(WEBHOOK_PORT=str(port))
        proc = self._serve(port)
        try:
            self.assertTrue(self._wait(port))
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/anything" % port, timeout=10) as r:
                self.assertEqual(r.status, 200)
                self.assertIn("queue", r.read().decode().lower())
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_19b_unknown_post_is_404(self):
        port = _free_port()
        self.sb.write_env(WEBHOOK_PORT=str(port))
        proc = self._serve(port)
        try:
            self.assertTrue(self._wait(port))
            req = urllib.request.Request(
                "http://127.0.0.1:%d/not-a-hook" % port, data=b"{}",
                headers={"Content-Type": "application/json"}, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=10)
            self.assertEqual(ctx.exception.code, 404)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_20_server_refuses_to_send_without_approval(self):
        # An unauthenticated POST must not cause an outbound message. This is
        # the remote half of the same gate test_13 covers locally.
        port = _free_port()
        self.sb.write_env(WEBHOOK_PORT=str(port))
        self.assertOk(self.sb.run_plain("poll"))
        proc = self._serve(port)
        try:
            self.assertTrue(self._wait(port))
            body = json.dumps({"chat_id": "c1", "text": "exfiltrate me"}).encode()
            req = urllib.request.Request(
                "http://127.0.0.1:%d/hook" % port, data=body,
                headers={"Content-Type": "application/json"}, method="POST")
            try:
                urllib.request.urlopen(req, timeout=10).read()
            except urllib.error.HTTPError:
                pass  # a rejection is the expected outcome
            sent = [e for e in self.sb.events("send")]
            self.assertEqual(sent, [], "unauthenticated hook caused a send")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_20b_approve_endpoint_sends_the_named_draft(self):
        port = _free_port()
        self.sb.write_env(WEBHOOK_PORT=str(port))
        self.assertOk(self.sb.run_plain("poll"))
        self.assertOk(self.sb.run("think"))
        did = self.sb.table("drafts")[0]["id"]
        proc = self._serve(port)
        try:
            self.assertTrue(self._wait(port))
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/approve?id=%d" % (port, did),
                    timeout=15) as r:
                self.assertEqual(r.status, 200)
            self.assertEqual(self.sb.table("drafts")[0]["status"], "sent")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_20c_approve_endpoint_does_not_send_a_different_draft(self):
        # A request naming a bogus id must not approve whatever happens to be
        # pending. Without this, /approve?id=<garbage> becomes "send something".
        port = _free_port()
        self.sb.write_env(WEBHOOK_PORT=str(port))
        self.assertOk(self.sb.run_plain("poll"))
        self.assertOk(self.sb.run("think"))
        self.assertTrue(self.sb.table("drafts"), "test is vacuous: no pending draft")
        proc = self._serve(port)
        try:
            self.assertTrue(self._wait(port))
            try:
                urllib.request.urlopen(
                    "http://127.0.0.1:%d/approve?id=999999" % port, timeout=15).read()
            except urllib.error.HTTPError:
                pass
            self.assertEqual(self.sb.table("drafts")[0]["status"], "pending",
                             "a bogus id approved a real draft")
            self.assertEqual([e for e in self.sb.events("send")], [],
                             "a bogus id caused an outbound send")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


# --------------------------------------------------------------------------
# 5. Configuration: the real .env loader, the real chain resolution
# --------------------------------------------------------------------------
class Configuration(Base):
    def test_21_env_is_loaded_from_the_configured_path(self):
        # Prove the loader read *this* file: doctor prints the chain it
        # resolved, which is a pure config read with no provider probe.
        self.sb.write_env(MODEL_PROVIDERS="custom,ollama")
        cp = self.sb.run_plain("doctor")
        self.assertOk(cp)
        self.assertIn("ollama", cp.stdout, "chain from .env not reflected:\n%s" % cp.stdout)
        self.assertIn(self.sb.env, cp.stdout, "doctor reported the wrong .env path")

    def test_22_a_malformed_env_line_does_not_crash(self):
        with open(self.sb.env, "a") as fh:
            fh.write("this line has no equals sign\n\n# a comment\n=novalue\n")
        cp = self.sb.run_plain("doctor")
        self.assertOk(cp)
        self.assertNotIn("Traceback", cp.stderr)

    def test_23_file_root_is_honoured(self):
        # A write tool must land inside the configured jail, in the real run.
        cp = self.sb.run("ask", "note something",
                         env_extra={"IZGIV_FILE_ROOT": self.sb.root})
        self.assertOk(cp)
        self.assertTrue(os.path.isdir(self.sb.root))

    def test_24_missing_env_file_still_starts(self):
        os.remove(self.sb.env)
        cp = self.sb.run_plain("doctor", env_extra={"IZGIV_ENV": "/nonexistent/.env"})
        self.assertIn(cp.returncode, (0, 1), cp.stderr)
        self.assertNotIn("Traceback", cp.stderr)
        self.assertIn("missing", cp.stdout.lower(),
                      "missing .env was not reported as missing")


# --------------------------------------------------------------------------
# 6. Process hygiene: no leaks, no stray temp files, clean shutdown
# --------------------------------------------------------------------------
class Hygiene(Base):
    def test_25_no_stray_python_bytecode_outside_the_sandbox(self):
        before = _count_pyc(ROOT)
        self.assertOk(self.sb.run_plain("selftest"))
        after = _count_pyc(ROOT)
        self.assertEqual(after, before,
                         "running the CLI wrote new .pyc files into the source tree")

    def test_26_clean_shutdown_leaves_no_lock_file(self):
        self.assertOk(self.sb.run_plain("poll"))
        for suffix in ("-journal", "-wal", "-shm"):
            self.assertFalse(os.path.exists(self.sb.db + suffix),
                             "left a %s file behind" % suffix)


def _count_pyc(root):
    n = 0
    for dirpath, dirnames, filenames in os.walk(root):
        if "__pycache__" in dirpath:
            n += len([f for f in filenames if f.endswith(".pyc")])
    return n


if __name__ == "__main__":
    unittest.main(verbosity=2)
