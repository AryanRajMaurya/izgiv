#!/usr/bin/env python3
"""izgiv — a small, owned AI agent runtime. Standard library only.

Channels   Unipile REST (LinkedIn, WhatsApp, Instagram, Telegram, Gmail, Outlook, IMAP)
Models     Anthropic, Gemini, any OpenAI-compatible endpoint (OpenAI, Groq,
           DeepSeek, OpenRouter, HF router, Ollama, your own server)
Tools      search, fetch, browser, screenshot, notes, files, drafts, shell
Runtime    bounded agent loop, provider fallback, budgets, scheduler, webhooks
Safety     approval-first outbound, SSRF guard, path jail, danger-tool gates

Examples
  python3 izgiv.py doctor                     # environment + config report
  python3 izgiv.py selftest                   # offline test suite, no keys needed
  python3 izgiv.py models                     # which model answers
  python3 izgiv.py ask "..."                  # agent with tools, prints trace
  python3 izgiv.py ask "..." --json           # same, machine readable
  python3 izgiv.py poll | think | followups   # comms loop steps
  python3 izgiv.py queue | approve ID         # outbound approval
  python3 izgiv.py jobs                       # run due scheduled jobs once
  python3 izgiv.py cli                        # interactive CLI chat + task queue REPL
  python3 izgiv.py web [--bind 0.0.0.0]       # web HUD console + voice + Render server
  python3 izgiv.py serve [--bind 0.0.0.0]     # alias for web mode
  python3 izgiv.py daemon                     # cron-less scheduler loop
  python3 izgiv.py demo                       # full loop against mock bridge
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import comms, config, loop, models, runtime, store, tools  # noqa: E402


def cmd_doctor(cfg):
    print("izgiv", __import__("harness").__version__)
    print("python    ", sys.version.split()[0])
    print("config     ", config.ENV_PATH, "(present)" if os.path.exists(config.ENV_PATH) else "(missing - using defaults)")
    print("database   ", store.DB)
    print("bridge     ", "MOCK" if cfg.get("MOCK") == "1" or not cfg.get("UNIPILE_KEY") else "Unipile live")
    chain = config.chain(cfg, "research")
    print("models     ", ", ".join(p["name"] for p in chain) or "NONE - set a provider key")
    try:
        print("chromium   ", tools._chrome(cfg))
    except Exception as e:
        print("chromium    MISSING:", e)
    print("tools      ", ", ".join(sorted(tools.REGISTRY)))
    print("budgets    ", "steps=%s seconds=%s toolcalls=%s" % (
        cfg["MAX_STEPS"], cfg["MAX_SECONDS"], cfg["MAX_TOOL_CALLS"]))
    print("outbound   ", "AUTO (unsafe)" if cfg.get("AUTO_SEND") == "1" else "approval required")
    print("shell      ", "enabled" if cfg.get("ALLOW_SHELL") == "1" else "disabled")


def cmd_selftest(cfg):
    results = []

    def check(name, fn):
        try:
            fn()
            results.append((name, True, ""))
        except Exception as e:
            results.append((name, False, str(e)[:200]))

    def ssrf():
        for bad in ("http://127.0.0.1/x", "http://localhost/x", "http://10.0.0.1/x",
                    "http://169.254.1.1/x", "ftp://h/x", "file:///etc/passwd"):
            try:
                tools.transport.check_url(bad)
                raise AssertionError("accepted %s" % bad)
            except ValueError:
                pass
        tools.transport.check_url("https://example.com/x")

    def pathjail():
        root = os.path.abspath(cfg.get("FILE_ROOT", "."))
        for bad in ("../../etc/passwd", "/etc/passwd"):
            try:
                tools._resolve(cfg, bad)
                raise AssertionError("escaped with %s" % bad)
            except ValueError:
                pass
        tools._resolve(cfg, "ok.txt")

    def schema():
        conn = store.connect()
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        conn.close()
        need = {"messages", "drafts", "followups", "notes", "reports", "jobs", "events"}
        assert need <= names, "missing tables: %s" % (need - names)

    def toolexec():
        out = tools.run("note", {"text": "selftest note"}, cfg)
        assert "saved" in out
        out = tools.run("search_notes", {"query": "selftest"}, cfg)
        assert "selftest" in out
        conn = store.connect()
        conn.execute("DELETE FROM notes WHERE text='selftest note'")
        conn.commit()
        conn.close()

    def badargs():
        try:
            tools.run("note", {}, cfg)
            raise AssertionError("accepted missing required arg")
        except ValueError:
            pass

    def gate():
        conn = store.connect()
        conn.execute("INSERT OR IGNORE INTO messages VALUES('st','t','c','s','x',?,0)", (store.now(),))
        conn.commit()
        conn.close()
        out = tools.run("draft_reply", {"message_id": "st", "text": "hi"}, cfg)
        assert "queued" in out
        try:
            tools.run("draft_reply", {"message_id": "does-not-exist", "text": "hi"}, cfg)
            raise AssertionError("accepted unknown message id")
        except ValueError:
            pass
        try:
            tools.run("send_message", {"chat_id": "c", "text": "x"}, cfg)
            raise AssertionError("send allowed without AUTO_SEND")
        except RuntimeError:
            pass
        conn = store.connect()
        conn.execute("DELETE FROM drafts WHERE message_id='st'")
        conn.execute("DELETE FROM messages WHERE id='st'")
        conn.commit()
        conn.close()

    def nodupes():
        conn = store.connect()
        conn.execute("INSERT OR IGNORE INTO messages VALUES('dupe','t','c','s','x',?,0)", (store.now(),))
        conn.commit()
        conn.close()
        a = store.add_draft("dupe", "first")
        b = store.add_draft("dupe", "second")
        assert a == b, "duplicate drafts created (%s vs %s)" % (a, b)
        n = store.connect().execute(
            "SELECT COUNT(*) c FROM drafts WHERE message_id='dupe' AND status='pending'"
        ).fetchone()["c"]
        assert n == 1, "expected 1 pending draft, got %s" % n
        conn = store.connect()
        conn.execute("DELETE FROM drafts WHERE message_id='dupe'")
        conn.execute("DELETE FROM messages WHERE id='dupe'")
        conn.commit()
        conn.close()

    def bridge():
        b = comms.bridge(cfg)
        assert b.chats(5)

    def loop_mock():
        # drive the real loop with a scripted model, proving budgets and trace
        orig = models.raw_call
        script = [
            '{"thought":"look it up","tool":"note","args":{"text":"scripted"}}',
            '{"thought":"done","answer":"scripted answer"}',
        ]
        state = {"i": 0}

        def fake(p, system, prompt, max_tokens=1200):
            i = state["i"]
            state["i"] += 1
            return script[min(i, len(script) - 1)]

        models.raw_call = fake
        try:
            res = loop.run(cfg, "test goal", max_steps=4)
            assert res.answer == "scripted answer", res.answer
            assert res.tool_calls == 1, res.tool_calls
            assert len(res.trace) == 2
        finally:
            models.raw_call = orig
        conn = store.connect()
        conn.execute("DELETE FROM notes WHERE text='scripted'")
        conn.commit()
        conn.close()

    def budget():
        orig = models.raw_call
        models.raw_call = lambda p, s, pr, max_tokens=1200: '{"thought":"x","tool":"note","args":{"text":"b"}}'
        try:
            res = loop.run(cfg, "loop forever", max_steps=3)
            assert res.error == "step budget exhausted without an answer", res.error
        finally:
            models.raw_call = orig
        conn = store.connect()
        conn.execute("DELETE FROM notes WHERE text='b'")
        conn.commit()
        conn.close()

    for name, fn in [("ssrf guard", ssrf), ("path jail", pathjail), ("db schema", schema),
                     ("tool exec", toolexec), ("arg validation", badargs),
                     ("draft gate", gate), ("no dupes", nodupes),
                     ("bridge", bridge), ("agent loop", loop_mock), ("budgets", budget)]:
        check(name, fn)

    width = max(len(n) for n, _, _ in results)
    for name, ok, err in results:
        print("%-*s %s %s" % (width, name, "PASS" if ok else "FAIL", err))
    bad = [n for n, ok, _ in results if not ok]
    print("\nselftest:", "all passed (%d)" % len(results) if not bad else "FAILED: " + ", ".join(bad))
    return 1 if bad else 0


def cmd_models(cfg):
    chain = config.chain(cfg, "research")
    if not chain:
        print("no model configured; add a provider key to .env or set CUSTOM_BASE/CUSTOM_KEY")
        return 1
    for p in chain:
        try:
            text = models.raw_call(p, "Reply with JSON only.",
                                   'Return exactly {"ok":true}', 50)
            models.parse_json(text)
            print("%-12s OK    %s" % (p["name"], p["model"] or "server default"))
            return 0
        except Exception as e:
            print("%-12s FAIL  %s" % (p["name"], str(e)[:120]))
    return 1


def cmd_ask(cfg, question):
    res = loop.ask(cfg, question)
    if cfg.get("_json"):
        print(json.dumps(res.as_dict(), indent=2, ensure_ascii=False))
        return 0 if not res.error else 1
    for t in res.trace:
        if "tool" in t:
            print("[%d] %s %s -> %s" % (t["step"], t["tool"], json.dumps(t.get("args", {}))[:90], t["status"]))
        else:
            print("[%d] answer" % t["step"])
    print()
    if res.error:
        print("ERROR:", res.error)
        if res.answer:
            print(res.answer)
        return 1
    print(res.answer)
    print("\n%d steps, %d tool calls, %.1fs, via %s" % (res.steps, res.tool_calls,
                                                       res.elapsed, res.provider))
    return 0


def cmd_queue(cfg):
    rows = store.pending_drafts()
    if not rows:
        print("no pending drafts")
        return 0
    for r in rows:
        print("#%-3s %s  %s" % (r["id"], r["message_id"], r["text"][:160]))
    return 0


def cmd_jobs(cfg):
    out = runtime.run_due(cfg)
    for name, res in out or [("(none)", "nothing due")]:
        print("%-10s %s" % (name, res))
    return 0


def cmd_demo(cfg):
    cfg = dict(cfg, MOCK="1")
    print("demo: mock bridge, scripted model\n")
    n = comms.poll(cfg)
    print("polled:", n, "new messages")
    print("conversations:\n" + comms.list_conversations(cfg, 5))
    orig = models.raw_call

    def fake(p, system, prompt, max_tokens=1200):
        import re as _re
        m = _re.search(r"[Mm]essage id=(\S+)", prompt)
        if m:
            mid = m.group(1).rstrip(",. ")
            return json.dumps({"thought": "reply politely", "tool": "draft_reply",
                               "args": {"message_id": mid,
                                        "text": "Thanks for reaching out - I have availability next week. "
                                                "Sending a couple of slots shortly."}})
        return '{"thought":"done","answer":"ok"}'

    models.raw_call = fake
    try:
        print("drafted:", loop.think(cfg))
    finally:
        models.raw_call = orig
    rows = store.pending_drafts()
    print("\npending drafts:")
    for r in rows:
        print("  #%s %s %s" % (r["id"], r["message_id"], r["text"][:80]))
    if rows:
        ok, msg = runtime.approve(cfg, rows[0]["id"])
        print("\napprove:", ok, msg)
    print("\njobs:", runtime.run_due(cfg))
    return 0



def cmd_cli(cfg, preset="izgiv"):
    """Interactive CLI mode: multi-turn terminal chat + background subagent queue."""
    import threading
    from voice import bridge, policy, prompts

    store.connect()
    stop_event = threading.Event()
    if cfg.get("TASK_WORKER", "1") != "0":
        threading.Thread(target=runtime._task_worker_loop, args=(cfg, stop_event), daemon=True).start()

    try:
        active_preset = prompts.resolve_preset(preset)
    except ValueError:
        active_preset = prompts.DEFAULT_PRESET

    limiter = policy.RateLimiter(capacity=16, refill_per_s=1.0)
    pending = None
    interactive = sys.stdin.isatty()
    print("izgiv cli mode  (preset: %s | /help for commands | /exit to quit)" % active_preset)

    try:
        while True:
            try:
                if interactive:
                    sys.stdout.write("you> ")
                    sys.stdout.flush()
                line = sys.stdin.readline()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not line:
                break
            text = line.strip()
            if not text:
                continue
            if text in ("/exit", "/quit", "exit", "quit"):
                break
            if text == "/help":
                print("Commands: /task <title | goal>  /tasks  /queue  /approve <id>  /preset <id>  /status  /exit")
                continue
            if text == "/status":
                cmd_doctor(cfg)
                continue
            if text == "/queue":
                cmd_queue(cfg)
                continue
            if text.startswith("/approve "):
                arg = text.split(None, 1)[1].strip()
                try:
                    ok, msg = runtime.approve(cfg, int(arg))
                    print(msg)
                except ValueError:
                    print("usage: /approve <draft-id>")
                continue
            if text.startswith("/preset "):
                cand = text.split(None, 1)[1].strip()
                try:
                    active_preset = prompts.resolve_preset(cand)
                    print("preset:", active_preset)
                except ValueError as e:
                    print("error:", e)
                continue
            if text == "/tasks":
                rows = store.list_tasks(15)
                if not rows:
                    print("no background tasks")
                for r in rows:
                    summary = (r.get("result") or r.get("error") or "")[:120].replace("\n", " ")
                    print("#%-3s [%-7s] %s â€” %s" % (r["id"], r["status"], r["title"], summary or r["goal"][:60]))
                continue
            if text.startswith("/task "):
                raw = text[6:].strip()
                if "|" in raw:
                    title, goal = [p.strip() for p in raw.split("|", 1)]
                else:
                    title, goal = raw[:60], raw
                tid = store.enqueue_task(title or goal[:60], goal, source="cli")
                store.log("task.queued", "#%s (%s) from cli" % (tid, (title or goal)[:80]))
                print("queued task #%s: %s" % (tid, title or goal[:60]))
                continue

            res = bridge.turn(cfg, text, mode="text", speaker="cli",
                              limiter=limiter, preset_id=active_preset, pending=pending)
            pending = None
            if res.needs_confirmation:
                pending = policy.PendingAction(res.needs_confirmation, res.pending_args)
            print("izgiv>", res.speech)
            if res.error:
                print("       (error: %s)" % res.error)
    finally:
        stop_event.set()
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["cli", "web", "doctor", "selftest", "models", "ask",
                                              "poll", "think", "followups", "queue", "approve",
                                              "jobs", "serve", "daemon", "demo", "status"])
    ap.add_argument("arg", nargs="?", help="question, draft id or provider")
    ap.add_argument("--mode", choices=["cli", "web"], help="explicitly launch cli or web mode")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--bind", help="override BIND for web/serve")
    ap.add_argument("--steps", type=int, help="override MAX_STEPS")
    ap.add_argument("--with-voice", action="store_true", help="also launch LiveKit voice worker in web mode")
    a = ap.parse_args(argv)

    cfg = config.load()
    if a.json:
        cfg["_json"] = "1"
    if a.bind:
        cfg["BIND"] = a.bind
    if a.steps:
        cfg["MAX_STEPS"] = str(a.steps)

    if a.cmd == "doctor":
        cmd_doctor(cfg); return 0
    if a.cmd == "selftest":
        return cmd_selftest(cfg)
    if a.cmd == "models":
        return cmd_models(cfg)
    if a.cmd == "ask":
        if not a.arg:
            print("usage: izgiv.py ask \"question\""); return 2
        return cmd_ask(cfg, a.arg)
    if a.cmd == "poll":
        print("polled:", comms.poll(cfg), "new messages"); return 0
    if a.cmd == "think":
        print("drafted:", loop.think(cfg)); return 0
    if a.cmd == "followups":
        rows = store.due_followups()
        for r in rows:
            print("#%s %s due %s" % (r["id"], r["message_id"], r["due"]))
        print("%d due" % len(rows)); return 0
    if a.cmd == "queue":
        return cmd_queue(cfg)
    if a.cmd == "approve":
        if not a.arg:
            print("usage: izgiv.py approve <draft-id>"); return 2
        ok, msg = runtime.approve(cfg, int(a.arg))
        print(msg); return 0 if ok else 1
    if a.cmd == "jobs":
        return cmd_jobs(cfg)
    if a.cmd is None:
        chosen = a.mode or cfg.get("IZGIV_MODE") or "cli"
        if chosen == "web":
            runtime.serve(cfg, with_voice=a.with_voice); return 0
        return cmd_cli(cfg)
    if a.cmd == "cli":
        return cmd_cli(cfg)
    if a.cmd in ("web", "serve"):
        runtime.serve(cfg, with_voice=a.with_voice); return 0
    if a.cmd == "daemon":
        runtime.daemon(cfg); return 0
    if a.cmd == "demo":
        return cmd_demo(cfg)
    if a.cmd == "status":
        cmd_doctor(cfg); return cmd_queue(cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
