"""Hermes-style Command Dashboard & Login Screen for izgiv."""
import html


def render_login_html(error="", rate_limited=False):
    err_block = ""
    if error:
        err_block = '<div class="err-box">%s</div>' % html.escape(error)
    disabled = "disabled" if rate_limited else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>izgiv — Unlock</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg:#08090a; --panel:#0f1011; --border:rgba(255,255,255,0.09);
      --text:#f7f8f8; --muted:#8a8f98; --accent:#5e6ad2; --accent2:#7170ff;
    }}
    * {{ box-sizing:border-box; -webkit-font-smoothing:antialiased; }}
    body {{
      margin:0; min-height:100svh; display:flex; align-items:center; justify-content:center;
      background: radial-gradient(700px 340px at 50% 10%, rgba(94,106,210,0.12), transparent 65%), var(--bg);
      color:var(--text); font-family:"Inter", system-ui, sans-serif; padding:20px;
    }}
    .card {{
      width:100%; max-width:400px; background:var(--panel); border:1px solid var(--border);
      border-radius:14px; padding:28px; box-shadow:0 24px 60px rgba(4,5,10,0.85);
    }}
    .kicker {{
      font-family:"JetBrains Mono", monospace; font-size:11px; letter-spacing:0.12em;
      text-transform:uppercase; color:var(--muted); display:flex; align-items:center; gap:8px; margin-bottom:12px;
    }}
    .dot {{ width:7px; height:7px; border-radius:50%; background:var(--accent2); }}
    h1 {{ margin:0 0 6px; font-size:22px; font-weight:600; letter-spacing:-0.02em; }}
    p {{ margin:0 0 20px; font-size:13.5px; color:var(--muted); line-height:1.5; }}
    label {{ display:block; font-size:12px; color:#d0d6e0; margin-bottom:6px; font-weight:500; }}
    input[type="password"] {{
      width:100%; padding:10px 12px; border-radius:8px; border:1px solid var(--border);
      background:#08090a; color:var(--text); font-size:14px; outline:none; margin-bottom:14px;
    }}
    input[type="password"]:focus {{ border-color:var(--accent2); }}
    button {{
      width:100%; padding:10px 14px; border-radius:8px; border:0;
      background:var(--accent); color:#fff; font-size:13.5px; font-weight:600; cursor:pointer;
    }}
    button:hover {{ background:var(--accent2); }}
    button:disabled {{ opacity:0.5; cursor:not-allowed; }}
    .err-box {{
      background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.35);
      color:#fca5a5; padding:9px 11px; border-radius:8px; font-size:12.5px; margin-bottom:14px;
    }}
  </style>
</head>
<body>
  <form class="card" method="POST" action="./login">
    <div class="kicker"><span class="dot"></span> IZGIV RUNTIME</div>
    <h1>Authentication Required</h1>
    <p>Enter your dashboard password to unlock izgiv voice control, background subagent queue, and outbound approvals.</p>
    {err_block}
    <label for="pw">Dashboard Password</label>
    <input id="pw" name="password" type="password" autocomplete="current-password" placeholder="••••••••••••" required autofocus {disabled} />
    <button type="submit" {disabled}>Unlock Runtime</button>
  </form>
</body>
</html>"""


def render_dashboard_html():
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>izgiv — Agent Command Console</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg:#08090a; --panel:#0f1011; --elev:#16171a; --hover:#1c1e22;
      --border:rgba(255,255,255,0.08); --border-s:rgba(255,255,255,0.14);
      --text:#f7f8f8; --sec:#d0d6e0; --muted:#8a8f98; --dim:#62666d;
      --accent:#5e6ad2; --accent2:#7170ff; --ok:#10b981; --warn:#f59e0b; --bad:#ef4444;
    }
    * { box-sizing:border-box; -webkit-font-smoothing:antialiased; }
    html, body {
      margin:0; min-height:100svh; background:var(--bg); color:var(--text);
      font-family:"Inter", -apple-system, BlinkMacSystemFont, sans-serif;
      font-feature-settings:"cv01","ss03"; overflow-x:hidden;
    }
    .mono {
      font-family:"JetBrains Mono", ui-monospace, monospace;
      font-variant-numeric:tabular-nums slashed-zero;
    }
    button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible {
      outline:2px solid var(--accent2); outline-offset:2px;
    }

    /* Top Command Bar */
    .topbar {
      min-height:52px; padding:8px 20px; border-bottom:1px solid var(--border);
      background:var(--panel); display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;
      position:sticky; top:0; z-index:40;
    }
    .brand { display:flex; align-items:center; gap:10px; }
    .pulse { width:8px; height:8px; border-radius:50%; background:var(--ok); box-shadow:0 0 10px rgba(16,185,129,0.7); }
    .brand-title { font-size:14px; font-weight:600; letter-spacing:-0.01em; }
    .telemetry { display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
    .chip {
      font-size:11px; padding:4px 9px; border-radius:6px; border:1px solid var(--border);
      background:rgba(255,255,255,0.02); color:var(--sec); white-space:nowrap; display:inline-flex; align-items:center; gap:6px;
    }
    .chip.ok { border-color:rgba(16,185,129,0.35); color:#6ee7b7; background:rgba(16,185,129,0.08); }
    .chip.warn { border-color:rgba(245,158,11,0.38); color:#fcd34d; background:rgba(245,158,11,0.08); }
    .chip.accent { border-color:rgba(113,112,255,0.45); color:#c7d2fe; background:rgba(94,106,210,0.14); }

    .btn {
      border:1px solid var(--border-s); background:var(--elev); color:var(--sec);
      padding:6px 11px; border-radius:7px; font-size:12px; font-weight:500;
      cursor:pointer; white-space:nowrap; display:inline-flex; align-items:center; gap:6px;
    }
    .btn:hover { background:var(--hover); color:var(--text); }
    .btn.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
    .btn.primary:hover { background:var(--accent2); }
    .btn.danger { border-color:rgba(239,68,68,0.4); color:#fca5a5; background:rgba(239,68,68,0.1); }
    .btn.sm { padding:4px 9px; font-size:11px; }
    .btn:disabled { opacity:0.5; cursor:not-allowed; }

    /* Shell Layout */
    .shell { max-width:1400px; margin:0 auto; padding:16px 20px 40px; display:flex; flex-direction:column; gap:16px; }
    .warn-banner {
      padding:10px 14px; border-radius:9px; border:1px solid rgba(245,158,11,0.35);
      background:rgba(245,158,11,0.08); color:#fde68a; font-size:12.5px; display:flex; align-items:center; justify-content:space-between; gap:10px;
    }
    .grid-main { display:grid; grid-template-columns:1.05fr 1fr; gap:16px; align-items:stretch; }
    @media (max-width:1020px) { .grid-main { grid-template-columns:1fr; } }

    .panel {
      background:var(--panel); border:1px solid var(--border); border-radius:12px;
      display:flex; flex-direction:column; overflow:hidden;
    }
    .panel-head {
      padding:11px 14px; border-bottom:1px solid var(--border); background:rgba(255,255,255,0.015);
      display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px;
    }
    .panel-title { font-size:12.5px; font-weight:600; color:var(--text); display:flex; align-items:center; gap:8px; }
    .panel-sub { font-size:11px; color:var(--muted); }

    /* Talk & Voice Console + TheRayan-inspired Audio Visualizer */
    .voice-stage {
      padding:10px 14px; border-bottom:1px solid var(--border);
      background: radial-gradient(380px 120px at 18% 50%, rgba(94,106,210,0.14), transparent 70%), #090a0c;
      display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap;
    }
    .voice-left { display:flex; align-items:center; gap:12px; min-width:0; }
    .voice-orb {
      width:36px; height:36px; border-radius:50%; position:relative; flex:0 0 36px;
      background: radial-gradient(circle at 35% 30%, #a5b4fc, #5e6ad2 60%, #1d2147 100%);
      box-shadow: 0 0 18px rgba(94,106,210,0.35);
      transition: transform 0.08s ease, box-shadow 0.15s ease;
    }
    .voice-orb.live { box-shadow: 0 0 26px rgba(16,185,129,0.55); background: radial-gradient(circle at 35% 30%, #6ee7b7, #10b981 60%, #0b3b2c 100%); }
    .voice-bars { display:flex; align-items:center; gap:3px; height:28px; }
    .voice-bar { width:3px; height:5px; border-radius:3px; background:rgba(165,180,252,0.45); transition: height 0.07s linear, background 0.15s ease; }
    .voice-bars.live .voice-bar { background:#34d399; }
    .voice-actions { display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
    .chat-feed {
      padding:14px; height:270px; overflow-y:auto; display:flex; flex-direction:column; gap:10px; background:#0b0c0e;
    }
    .msg {
      padding:10px 12px; border-radius:9px; border:1px solid var(--border); font-size:13px; line-height:1.5; max-width:92%;
    }
    .msg.user { align-self:flex-end; background:rgba(94,106,210,0.14); border-color:rgba(113,112,255,0.35); }
    .msg.agent { align-self:flex-start; background:var(--elev); }
    .msg-meta { font-size:10.5px; color:var(--muted); margin-top:5px; display:flex; flex-wrap:wrap; gap:8px; }

    .confirm-bar {
      margin:0 14px 10px; padding:10px 12px; border-radius:8px;
      background:rgba(245,158,11,0.1); border:1px solid rgba(245,158,11,0.4);
      display:flex; align-items:center; justify-content:space-between; gap:10px; font-size:12px;
    }

    .talk-controls { padding:12px 14px; border-top:1px solid var(--border); display:flex; flex-direction:column; gap:9px; }
    .talk-row { display:flex; gap:8px; align-items:center; }
    input[type="text"], textarea, select {
      background:#08090a; border:1px solid var(--border); color:var(--text);
      border-radius:8px; padding:8px 10px; font-family:inherit; font-size:13px;
    }
    .talk-row input[type="text"] { flex:1; min-width:0; }

    /* Task Queue */
    .task-form { padding:12px 14px; border-bottom:1px solid var(--border); display:flex; flex-direction:column; gap:8px; }
    .task-form-row { display:flex; gap:8px; }
    .task-form-row input { flex:1; min-width:0; }
    .task-list { padding:12px 14px; height:335px; overflow-y:auto; display:flex; flex-direction:column; gap:8px; background:#0b0c0e; }
    .task-card {
      padding:10px 12px; border-radius:9px; border:1px solid var(--border); background:var(--panel);
      display:flex; flex-direction:column; gap:6px;
    }
    .task-top { display:flex; align-items:center; justify-content:space-between; gap:8px; }
    .st-pill {
      font-size:10px; font-weight:600; padding:2px 7px; border-radius:999px; text-transform:uppercase; letter-spacing:0.06em;
    }
    .st-queued { background:rgba(245,158,11,0.14); color:#fcd34d; }
    .st-running { background:rgba(113,112,255,0.2); color:#a5b4fc; }
    .st-done { background:rgba(16,185,129,0.14); color:#6ee7b7; }
    .st-failed, .st-cancelled { background:rgba(239,68,68,0.14); color:#fca5a5; }
    .task-result { font-size:12px; color:var(--sec); white-space:pre-wrap; line-height:1.45; background:#08090a; padding:8px 10px; border-radius:7px; border:1px solid var(--border); }
    details summary { cursor:pointer; font-size:11px; color:var(--muted); }
    pre { margin:6px 0 0; font-size:11px; overflow-x:auto; color:var(--muted); background:#08090a; padding:8px; border-radius:6px; }

    /* Hermes Ops Tabs */
    .tabs { display:flex; flex-wrap:wrap; gap:4px; }
    .tab {
      background:transparent; border:1px solid transparent; color:var(--muted);
      padding:5px 10px; border-radius:6px; font-size:12px; font-weight:500; cursor:pointer;
    }
    .tab.active { background:rgba(94,106,210,0.15); border-color:rgba(113,112,255,0.4); color:var(--text); }
    .ops-body { padding:14px; min-height:240px; max-height:380px; overflow-y:auto; }
    .row-card {
      padding:10px 12px; border-radius:8px; border:1px solid var(--border); background:#0b0c0e;
      display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; margin-bottom:8px;
    }
    .ops-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(290px, 1fr)); gap:10px; }
    .kv { padding:10px 12px; border-radius:8px; border:1px solid var(--border); background:#0b0c0e; }
    .kv .k { font-size:10.5px; color:var(--muted); text-transform:uppercase; letter-spacing:0.08em; }
    .kv .v { font-size:13px; margin-top:4px; word-break:break-word; }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="pulse" id="healthPulse"></span>
      <span class="brand-title">IZGIV</span>
      <span class="mono panel-sub" id="uptimeChip">uptime 0s</span>
    </div>

    <div class="telemetry">
      <span class="chip accent mono" id="modelsChip">models: loading...</span>
      <span class="chip mono" id="queueChip">tasks: 0 queued · 0 running</span>
      <span class="chip mono" id="selfPingChip">self-ping: standby</span>
      <span class="chip mono" id="voiceChip">livekit: checking</span>
      <button type="button" class="btn sm" id="logoutBtn" style="display:none;" onclick="doLogout()">Lock</button>
    </div>
  </header>

  <main class="shell">
    <div id="authWarnBanner" class="warn-banner" style="display:none;">
      <span><strong>Unauthenticated Local Mode:</strong> Set <code>DASHBOARD_PASSWORD</code> before exposing publicly or deploying to Render.</span>
      <span class="mono">AUTO_SEND=0 · FILE_ROOT jailed</span>
    </div>

    <!-- Primary Simultaneous Talk + Background Task Subagent Workspace -->
    <div class="grid-main">
      <!-- Left: Live Voice & Conversation -->
      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">izgiv Voice &amp; Live Turn Console</div>
            <div class="panel-sub">Talk or type simultaneously while the background subagent works the queue</div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
            <select id="presetSelect" title="Server-owned prompt preset">
              <option value="izgiv">Preset: izgiv</option>
              <option value="analyst">Preset: analyst</option>
              <option value="concise">Preset: concise</option>
            </select>
            <select id="voiceSelect" title="Gemini Live voice persona">
              <option value="Aoede">Voice: Aoede</option>
              <option value="Puck">Voice: Puck</option>
              <option value="Charon">Voice: Charon</option>
              <option value="Kore">Voice: Kore</option>
              <option value="Fenrir">Voice: Fenrir</option>
            </select>
          </div>
        </div>

        <div class="voice-stage">
          <div class="voice-left">
            <div class="voice-orb" id="voiceOrb"></div>
            <div>
              <div style="font-size:12px;font-weight:600;display:flex;align-items:center;gap:8px;">
                <span>Live Audio Stage</span>
                <span class="chip mono" id="voiceStateChip">standby</span>
              </div>
              <div class="voice-bars" id="voiceBars" aria-hidden="true">
                <span class="voice-bar"></span><span class="voice-bar"></span><span class="voice-bar"></span><span class="voice-bar"></span>
                <span class="voice-bar"></span><span class="voice-bar"></span><span class="voice-bar"></span><span class="voice-bar"></span>
                <span class="voice-bar"></span><span class="voice-bar"></span><span class="voice-bar"></span><span class="voice-bar"></span>
                <span class="voice-bar"></span><span class="voice-bar"></span>
              </div>
            </div>
          </div>
          <div class="voice-actions">
            <button type="button" class="btn primary sm" id="callBtn" onclick="toggleVoiceCall()">Start Voice Call</button>
            <button type="button" class="btn sm" id="muteBtn" style="display:none;" onclick="toggleCallMute()">Mute Mic</button>
          </div>
          <div id="lkAudioMount" style="display:none;"></div>
        </div>

        <div class="chat-feed" id="chatFeed">
          <div class="msg agent">
            Ready. Ask me a quick question or tell me to queue a multi-step job for the background subagent — you can keep talking while it runs.
            <div class="msg-meta mono"><span>policy: AUTO_SEND=0, shell=disabled</span><span>bridge: active</span></div>
          </div>
        </div>

        <div id="confirmBar" class="confirm-bar" style="display:none;">
          <span id="confirmText">Pending confirmation</span>
          <div style="display:flex;gap:6px;">
            <button type="button" class="btn sm primary" onclick="sendTurn('yes')">Confirm</button>
            <button type="button" class="btn sm danger" onclick="sendTurn('cancel')">Cancel</button>
          </div>
        </div>

        <div class="talk-controls">
          <form class="talk-row" onsubmit="event.preventDefault(); sendTurn();">
            <input id="turnInput" type="text" placeholder="Talk to izgiv (e.g. 'Check unread messages' or 'Queue research on...')..." autocomplete="off" />
            <button type="button" class="btn" id="micBtn" onclick="toggleMic()" title="Browser Speech-to-Text">Mic</button>
            <button type="button" class="btn" id="ttsBtn" onclick="toggleTts()" title="Speak replies aloud">TTS: Off</button>
            <button type="submit" class="btn primary" id="sendTurnBtn">Send</button>
          </form>
        </div>
      </section>

      <!-- Right: Background Task Subagent Queue -->
      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">Background Subagent Task Queue</div>
            <div class="panel-sub">Non-blocking worker thread running bounded loop.run() with live traces</div>
          </div>
          <span class="mono panel-sub" id="workerStateLabel">worker: standby</span>
        </div>

        <form class="task-form" onsubmit="event.preventDefault(); enqueueNewTask();">
          <div class="task-form-row">
            <input id="taskTitle" type="text" placeholder="Task title (optional)" style="max-width:190px;" />
            <input id="taskGoal" type="text" placeholder="Describe background goal for the subagent to run..." required />
            <button type="submit" class="btn primary" id="enqueueBtn">Queue Task</button>
          </div>
        </form>

        <div class="task-list" id="taskList"></div>
      </section>
    </div>

    <!-- Bottom: Hermes Operations Panels (Outbound Queue, Jobs & Self-Ping, Workspace, Audit, Render) -->
    <section class="panel">
      <div class="panel-head">
        <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">
          <span class="panel-title">Operations &amp; Outbound Queue</span>
          <div class="tabs">
            <button type="button" class="tab active" data-tab="drafts" onclick="switchTab('drafts')">Outbound Queue (<span id="draftCount">0</span>)</button>
            <button type="button" class="tab" data-tab="jobs" onclick="switchTab('jobs')">Jobs &amp; Self-Ping</button>
            <button type="button" class="tab" data-tab="workspace" onclick="switchTab('workspace')">Notes &amp; Files</button>
            <button type="button" class="tab" data-tab="events" onclick="switchTab('events')">Audit Ledger</button>
            <button type="button" class="tab" data-tab="render" onclick="switchTab('render')">Render Hosting</button>
          </div>
        </div>
        <button type="button" class="btn sm" onclick="refreshState()">Refresh</button>
      </div>
      <div class="ops-body" id="opsBody"></div>
    </section>
  </main>

  <script>
    let state = null;
    let activeTab = "drafts";
    let ttsEnabled = false;
    let recog = null;
    let listening = false;
    let callActive = false;
    let callMuted = false;
    let lkRoom = null;
    let audioCtx = null;
    let audioStream = null;
    let meterRaf = null;

    function esc(s) {
      return String(s ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c]));
    }

    function appendMsg(who, text, meta) {
      const feed = document.getElementById("chatFeed");
      const div = document.createElement("div");
      div.className = "msg " + who;
      div.innerHTML = esc(text) + (meta ? '<div class="msg-meta mono">' + meta + '</div>' : "");
      feed.appendChild(div);
      feed.scrollTop = feed.scrollHeight;
    }

    function speakText(txt) {
      if (!ttsEnabled || !("speechSynthesis" in window) || !txt) return;
      try {
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(txt);
        u.rate = 1.03;
        window.speechSynthesis.speak(u);
      } catch {}
    }

    function toggleTts() {
      ttsEnabled = !ttsEnabled;
      document.getElementById("ttsBtn").textContent = ttsEnabled ? "TTS: On" : "TTS: Off";
    }

    function setVoiceUi(statusText, live) {
      const chip = document.getElementById("voiceStateChip");
      const orb = document.getElementById("voiceOrb");
      const bars = document.getElementById("voiceBars");
      const btn = document.getElementById("callBtn");
      const muteBtn = document.getElementById("muteBtn");
      if (chip) chip.textContent = statusText;
      if (orb) orb.classList.toggle("live", !!live);
      if (bars) bars.classList.toggle("live", !!live);
      if (btn) {
        btn.textContent = callActive ? "End Voice Call" : "Start Voice Call";
        btn.className = "btn sm " + (callActive ? "danger" : "primary");
      }
      if (muteBtn) {
        muteBtn.style.display = callActive ? "inline-flex" : "none";
        muteBtn.textContent = callMuted ? "Unmute Mic" : "Mute Mic";
      }
    }

    function stopAudioMeter() {
      if (meterRaf) { cancelAnimationFrame(meterRaf); meterRaf = null; }
      if (audioStream) {
        audioStream.getTracks().forEach(t => t.stop());
        audioStream = null;
      }
      const orb = document.getElementById("voiceOrb");
      if (orb) orb.style.transform = "scale(1)";
      document.querySelectorAll("#voiceBars .voice-bar").forEach((b, i) => {
        b.style.height = (4 + (i % 3) * 2) + "px";
      });
    }

    function startAudioMeter(stream) {
      stopAudioMeter();
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC || !stream) return;
        audioCtx = audioCtx || new AC();
        const src = audioCtx.createMediaStreamSource(stream);
        const analyser = audioCtx.createAnalyser();
        analyser.fftSize = 64;
        src.connect(analyser);
        const bins = new Uint8Array(analyser.frequencyBinCount);
        const barEls = Array.from(document.querySelectorAll("#voiceBars .voice-bar"));
        const orb = document.getElementById("voiceOrb");
        function tick() {
          if (!callActive && !listening) return;
          analyser.getByteFrequencyData(bins);
          let sum = 0;
          barEls.forEach((b, idx) => {
            const v = bins[idx % bins.length] || 0;
            sum += v;
            b.style.height = Math.max(4, Math.min(26, Math.round((v / 255) * 26))) + "px";
          });
          const avg = sum / Math.max(1, barEls.length * 255);
          if (orb) orb.style.transform = "scale(" + (1 + avg * 0.28).toFixed(3) + ")";
          meterRaf = requestAnimationFrame(tick);
        }
        tick();
      } catch {}
    }

    async function loadLiveKitClient() {
      if (window.LivekitClient) return window.LivekitClient;
      await new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = "https://cdn.jsdelivr.net/npm/livekit-client@2.9.1/dist/livekit-client.umd.min.js";
        s.onload = resolve;
        s.onerror = () => reject(new Error("Could not load LiveKit WebRTC SDK"));
        document.head.appendChild(s);
      });
      return window.LivekitClient;
    }

    async function toggleVoiceCall() {
      if (callActive) {
        await endVoiceCall();
        return;
      }
      await startVoiceCall();
    }

    async function toggleCallMute() {
      if (!callActive) return;
      callMuted = !callMuted;
      if (lkRoom && lkRoom.localParticipant) {
        try { await lkRoom.localParticipant.setMicrophoneEnabled(!callMuted); } catch {}
      }
      setVoiceUi(callMuted ? "muted" : "livekit connected", !callMuted);
    }

    async function endVoiceCall() {
      callActive = false;
      callMuted = false;
      if (recog && listening) { try { recog.stop(); } catch {} }
      if (lkRoom) {
        try { await lkRoom.disconnect(); } catch {}
        lkRoom = null;
      }
      const mount = document.getElementById("lkAudioMount");
      if (mount) mount.innerHTML = "";
      stopAudioMeter();
      setVoiceUi("standby", false);
    }

    async function startVoiceCall() {
      const preset = document.getElementById("presetSelect").value;
      const voice = document.getElementById("voiceSelect").value;
      callActive = true;
      callMuted = false;
      setVoiceUi("connecting...", true);
      try {
        const r = await fetch("./api/voice/token", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ room: "izgiv-live", preset, voice }),
        });
        if (r.status === 401) { window.location.reload(); return; }
        const d = await r.json();
        if (!d.configured) {
          // Smooth hands-free browser voice conversation fallback when LiveKit env vars are unset
          setVoiceUi("browser voice mode", true);
          ttsEnabled = true;
          document.getElementById("ttsBtn").textContent = "TTS: On";
          appendMsg("agent", "LiveKit keys are not set yet — running in hands-free Browser Voice Loop (" + esc(voice) + "). Set LIVEKIT_URL / API keys on Render for full-duplex WebRTC audio.", "<span>voice loop active</span>");
          try {
            if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
              audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
              startAudioMeter(audioStream);
            }
          } catch {}
          startContinuousSpeechLoop();
          return;
        }

        const LK = await loadLiveKitClient();
        const room = new LK.Room({
          adaptiveStream: true,
          dynacast: true,
          publishDefaults: { stopMicTrackOnMute: true },
        });
        lkRoom = room;

        room.on(LK.RoomEvent.TrackSubscribed, (track) => {
          if (track.kind === LK.Track.Kind.Audio) {
            const el = track.attach();
            el.autoplay = true;
            document.getElementById("lkAudioMount").appendChild(el);
            if (track.mediaStream) startAudioMeter(track.mediaStream);
            setVoiceUi("izgiv speaking", true);
          }
        });
        room.on(LK.RoomEvent.TrackUnsubscribed, (track) => {
          track.detach().forEach(el => el.remove());
        });
        room.on(LK.RoomEvent.DataReceived, (payload, participant, kind, topic) => {
          if (topic !== "izgiv.turn") return;
          try {
            const msg = JSON.parse(new TextDecoder().decode(payload));
            if (msg.utterance) appendMsg("user", msg.utterance, "<span>voice</span>");
            if (msg.speech) appendMsg("agent", msg.speech, "<span>livekit · " + esc(d.voice || voice) + "</span>");
            refreshState();
          } catch {}
        });
        room.on(LK.RoomEvent.Disconnected, () => {
          if (callActive) endVoiceCall();
        });

        await room.connect(d.url, d.token);
        await room.localParticipant.setMicrophoneEnabled(true);
        setVoiceUi("livekit · " + (d.voice || voice), true);
        appendMsg("agent", "Connected to LiveKit room " + d.room + " (voice: " + (d.voice || voice) + ", preset: " + (d.preset || preset) + "). Start talking — queued background tasks keep running without blocking speech.", "<span>webrtc live</span>");
      } catch (e) {
        appendMsg("agent", "Voice call error: " + e.message, "");
        await endVoiceCall();
      }
    }

    function startContinuousSpeechLoop() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        appendMsg("agent", "Browser SpeechRecognition is unavailable in this browser — type below or use LiveKit on Render.", "");
        return;
      }
      if (listening && recog) return;
      recog = new SR();
      recog.lang = "en-US";
      recog.interimResults = false;
      listening = true;
      document.getElementById("micBtn").textContent = "Listening...";
      recog.onresult = async (e) => {
        const text = e.results[0][0].transcript;
        document.getElementById("turnInput").value = text;
        await sendTurn(text);
      };
      recog.onend = () => {
        listening = false;
        document.getElementById("micBtn").textContent = "Mic";
        if (callActive && !lkRoom) {
          setTimeout(() => { if (callActive) startContinuousSpeechLoop(); }, 350);
        }
      };
      try { recog.start(); } catch {}
    }

    function toggleMic() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        appendMsg("agent", "Browser speech recognition is unavailable here — type below or click Start Voice Call.", "");
        return;
      }
      if (listening && recog) {
        recog.stop();
        return;
      }
      recog = new SR();
      recog.lang = "en-US";
      recog.interimResults = false;
      listening = true;
      document.getElementById("micBtn").textContent = "Listening...";
      recog.onresult = (e) => {
        const text = e.results[0][0].transcript;
        document.getElementById("turnInput").value = text;
        sendTurn(text);
      };
      recog.onend = () => {
        listening = false;
        document.getElementById("micBtn").textContent = "Mic";
      };
      recog.start();
    }

    async function sendTurn(overrideText) {
      const input = document.getElementById("turnInput");
      const text = (overrideText ?? input.value).trim();
      if (!text) return;
      if (!overrideText) input.value = "";
      appendMsg("user", text, "");
      const btn = document.getElementById("sendTurnBtn");
      btn.disabled = true;
      try {
        const r = await fetch("./api/turn", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, preset: document.getElementById("presetSelect").value }),
        });
        if (r.status === 401) { window.location.reload(); return; }
        const data = await r.json();
        const meta = [
          data.provider ? "provider: " + esc(data.provider) : "",
          data.elapsed_s != null ? data.elapsed_s + "s" : "",
          data.error ? "err: " + esc(data.error) : ""
        ].filter(Boolean).map(x => "<span>" + x + "</span>").join("");
        appendMsg("agent", data.speech || data.error || "(no response)", meta);
        speakText(data.speech || "");
        const bar = document.getElementById("confirmBar");
        if (data.needs_confirmation) {
          bar.style.display = "flex";
          document.getElementById("confirmText").textContent = "Confirm action: " + data.needs_confirmation;
        } else {
          bar.style.display = "none";
        }
        refreshState();
      } catch (e) {
        appendMsg("agent", "Request failed: " + e.message, "");
      } finally {
        btn.disabled = false;
      }
    }

    async function enqueueNewTask() {
      const titleEl = document.getElementById("taskTitle");
      const goalEl = document.getElementById("taskGoal");
      const goal = goalEl.value.trim();
      if (!goal) return;
      const btn = document.getElementById("enqueueBtn");
      btn.disabled = true;
      try {
        const r = await fetch("./api/tasks", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: titleEl.value.trim(), goal, source: "dashboard" }),
        });
        if (r.status === 401) { window.location.reload(); return; }
        titleEl.value = "";
        goalEl.value = "";
        await refreshState();
      } finally {
        btn.disabled = false;
      }
    }

    async function cancelTask(id) {
      await fetch("./api/tasks/cancel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id }),
      });
      refreshState();
    }

    async function approveDraft(id) {
      const r = await fetch("./api/drafts/approve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id }),
      });
      const d = await r.json();
      appendMsg("agent", d.message || (d.ok ? "Sent" : "Failed"), "<span>outbound approve</span>");
      refreshState();
    }

    async function dismissDraft(id) {
      await fetch("./api/drafts/dismiss", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id }),
      });
      refreshState();
    }

    async function runJobNow(name) {
      const r = await fetch("./api/jobs/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      const d = await r.json();
      appendMsg("agent", "Job " + name + ": " + (d.result || d.error || "done"), "");
      refreshState();
    }

    async function triggerPing() {
      await fetch("./api/ping", { method: "POST" });
      refreshState();
    }

    async function addNoteSubmit() {
      const el = document.getElementById("newNoteInput");
      const txt = (el?.value || "").trim();
      if (!txt) return;
      await fetch("./api/notes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: txt }),
      });
      el.value = "";
      refreshState();
    }

    // End of action handlers

    async function doLogout() {
      await fetch("./logout", { method: "POST" });
      window.location.reload();
    }

    function switchTab(t) {
      activeTab = t;
      document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.tab === t));
      renderOps();
    }

    function renderTasks() {
      const list = document.getElementById("taskList");
      const tasks = state?.tasks || [];
      if (!tasks.length) {
        list.innerHTML = '<div class="panel-sub" style="padding:18px;text-align:center;">No background tasks yet. Queue a multi-step goal above or ask izgiv in voice/chat to delegate one.</div>';
        return;
      }
      list.innerHTML = tasks.map(t => {
        const cls = "st-" + (t.status || "queued");
        const canCancel = t.status === "queued";
        const body = t.result || t.error || (t.status === "running" ? "Background subagent executing..." : "Waiting in queue...");
        return '<div class="task-card">' +
          '<div class="task-top">' +
            '<div style="min-width:0;"><span class="mono" style="color:var(--muted);font-size:11px;">#' + t.id + '</span> <strong style="font-size:13px;">' + esc(t.title || t.goal.slice(0, 60)) + '</strong></div>' +
            '<div style="display:flex;align-items:center;gap:6px;">' +
              '<span class="st-pill ' + cls + '">' + esc(t.status) + '</span>' +
              (canCancel ? '<button class="btn sm danger" onclick="cancelTask(' + t.id + ')">Cancel</button>' : '') +
            '</div>' +
          '</div>' +
          '<div class="panel-sub">' + esc(t.goal) + '</div>' +
          '<div class="task-result">' + esc(body) + '</div>' +
          '<div class="msg-meta mono"><span>src: ' + esc(t.source) + '</span><span>steps: ' + (t.steps || 0) + '</span><span>tools: ' + (t.tool_calls || 0) + '</span>' + (t.provider ? '<span>via: ' + esc(t.provider) + '</span>' : '') + '</div>' +
          (t.trace_json ? '<details><summary>Step trace</summary><pre>' + esc(t.trace_json) + '</pre></details>' : '') +
        '</div>';
      }).join("");
    }

    function renderOps() {
      const body = document.getElementById("opsBody");
      if (!state) return;

      if (activeTab === "drafts") {
        const drafts = state.drafts || [];
        if (!drafts.length) {
          body.innerHTML = '<div class="panel-sub">Outbound approval queue is empty. Run <strong>poll</strong> + <strong>think</strong> in Jobs to inspect inbox threads.</div>';
          return;
        }
        body.innerHTML = drafts.map(d => {
          const pend = d.status === "pending";
          return '<div class="row-card">' +
            '<div style="flex:1;min-width:240px;">' +
              '<div style="font-size:12px;margin-bottom:4px;"><span class="mono" style="color:var(--muted);">#' + d.id + '</span> <span class="st-pill st-' + (pend ? "queued" : "done") + '">' + esc(d.status) + '</span> <span class="panel-sub">thread ' + esc(d.message_id) + '</span></div>' +
              '<div style="font-size:13px;">' + esc(d.text) + '</div>' +
            '</div>' +
            (pend ? '<div style="display:flex;gap:6px;"><button class="btn sm primary" onclick="approveDraft(' + d.id + ')">Approve &amp; Send</button><button class="btn sm danger" onclick="dismissDraft(' + d.id + ')">Dismiss</button></div>' : '') +
          '</div>';
        }).join("");
      } else if (activeTab === "jobs") {
        const sp = state.self_ping || {};
        const jobs = state.jobs || [];
        body.innerHTML =
          '<div class="row-card" style="border-color:rgba(113,112,255,0.3);">' +
            '<div>' +
              '<strong>Render Self-Ping Keeper</strong> ' +
              '<span class="chip ' + (sp.enabled ? "ok" : "warn") + ' mono">' + (sp.enabled ? "ACTIVE" : "SET RENDER_EXTERNAL_URL / SELF_PING_URL") + '</span>' +
              '<div class="panel-sub mono" style="margin-top:4px;">target: ' + esc(sp.target || "(none configured yet)") + ' · interval: ' + (sp.interval_s || 600) + 's · pings: ' + (sp.pings || 0) + (sp.last_status ? ' · last HTTP ' + sp.last_status : '') + '</div>' +
            '</div>' +
            '<button class="btn sm" onclick="triggerPing()">Ping Now</button>' +
          '</div>' +
          jobs.map(j =>
            '<div class="row-card">' +
              '<div><strong>' + esc(j.name) + '</strong> <span class="panel-sub">(' + esc(j.payload) + ')</span><div class="panel-sub mono">every ' + esc(j.every_s) + 's · last: ' + esc(j.last_run || "never") + ' · next: ' + esc(j.next_run || "-") + '</div></div>' +
              '<button class="btn sm" data-job="' + esc(j.name) + '" onclick="runJobNow(this.dataset.job)">Run Now</button>' +
            '</div>'
          ).join("");
      } else if (activeTab === "workspace") {
        const notes = state.notes || [];
        const files = state.files || [];
        body.innerHTML =
          '<form class="talk-row" style="margin-bottom:12px;" onsubmit="event.preventDefault(); addNoteSubmit();">' +
            '<input id="newNoteInput" type="text" placeholder="Save a persistent note into izgiv memory..." />' +
            '<button type="submit" class="btn primary sm">Save Note</button>' +
          '</form>' +
          '<div class="ops-grid">' +
            '<div><div class="panel-sub" style="margin-bottom:6px;">MEMORY NOTES (' + notes.length + ')</div>' +
              (notes.map(n => '<div class="kv" style="margin-bottom:6px;"><div class="k mono">' + esc(n.ts) + '</div><div class="v">' + esc(n.text) + '</div></div>').join("") || '<div class="panel-sub">No notes yet.</div>') +
            '</div>' +
            '<div><div class="panel-sub" style="margin-bottom:6px;">JAILED WORKSPACE FILES (FILE_ROOT)</div>' +
              (files.map(f => '<div class="kv" style="margin-bottom:6px;"><div class="v mono">' + esc(f) + '</div></div>').join("") || '<div class="panel-sub">Empty directory.</div>') +
            '</div>' +
          '</div>';
      } else if (activeTab === "events") {
        const ev = state.events || [];
        body.innerHTML = ev.map(e =>
          '<div class="row-card" style="padding:7px 10px;">' +
            '<div style="font-size:12px;"><span class="chip accent mono">' + esc(e.kind) + '</span> <span style="margin-left:6px;">' + esc(e.detail) + '</span></div>' +
            '<span class="mono panel-sub">' + esc(e.ts) + '</span>' +
          '</div>'
        ).join("") || '<div class="panel-sub">No audit events recorded yet.</div>';
      } else if (activeTab === "render") {
        const rd = state.render || {};
        const items = [
          ["Auth / Password Lock", rd.auth_enabled ? "Protected (DASHBOARD_PASSWORD / AUTH_TOKEN active)" : "OPEN — set DASHBOARD_PASSWORD on Render"],
          ["Bind & Port", rd.bind + ":" + rd.port + " (auto-reads Render $PORT)"],
          ["External Self-Ping", rd.self_ping_target ? "Active (" + rd.self_ping_target + ")" : "Unset — Render sets RENDER_EXTERNAL_URL automatically on web deploy"],
          ["LiveKit Realtime Voice", rd.livekit_configured ? "Configured (" + rd.livekit_url + ")" : "Not set (optional; browser Voice Turn API works without LiveKit)"],
          ["SQLite Persistence", rd.db_path + " — Warning: Render Free disk resets on deploy unless mounted on Persistent Disk or external DB"],
          ["512 MB Free RAM Fit", "Core + Task Queue + Self-Ping (~45 MB) & Gemini LiveKit worker fit under 512 MB when headless Chromium is left off"],
        ];
        body.innerHTML = '<div class="ops-grid">' + items.map(([k, v]) =>
          '<div class="kv"><div class="k">' + esc(k) + '</div><div class="v">' + esc(v) + '</div></div>'
        ).join("") + '</div>';
      }
    }

    async function refreshState() {
      try {
        const r = await fetch("./api/state");
        if (r.status === 401) { window.location.reload(); return; }
        state = await r.json();
        document.getElementById("uptimeChip").textContent = "uptime " + (state.uptime_s || 0) + "s";
        document.getElementById("modelsChip").textContent = "models: " + ((state.models || []).join(", ") || "none");
        const qc = state.task_counts || {};
        document.getElementById("queueChip").textContent = "tasks: " + (qc.queued || 0) + " queued · " + (qc.running || 0) + " running · " + (qc.done || 0) + " done";
        document.getElementById("workerStateLabel").textContent = state.worker_active ? "worker: active" : "worker: off";

        const sp = state.self_ping || {};
        const spEl = document.getElementById("selfPingChip");
        spEl.textContent = sp.enabled ? ("self-ping: " + (sp.last_status || "armed") + " (" + (sp.pings || 0) + ")") : "self-ping: standby";
        spEl.className = "chip mono " + (sp.enabled && sp.last_ok !== false ? "ok" : "");

        const vc = state.render || {};
        const vEl = document.getElementById("voiceChip");
        vEl.textContent = vc.livekit_configured ? "livekit: configured" : "livekit: browser-turn mode";
        vEl.className = "chip mono " + (vc.livekit_configured ? "ok" : "");

        document.getElementById("logoutBtn").style.display = vc.auth_enabled ? "inline-flex" : "none";
        document.getElementById("authWarnBanner").style.display = vc.auth_enabled ? "none" : "flex";

        const pendDrafts = (state.drafts || []).filter(d => d.status === "pending").length;
        document.getElementById("draftCount").textContent = pendDrafts;

        renderTasks();
        renderOps();
      } catch {}
    }

    refreshState();
    setInterval(refreshState, 3000);
  </script>
</body>
</html>"""
