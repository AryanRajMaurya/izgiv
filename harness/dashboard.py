"""TheFriday-inspired, anti-slop compliant Command Console & Login UI for izgiv."""
import html


def render_login_html(error="", rate_limited=False):
    err_block = ""
    if error:
        err_block = '<div class="err-box" role="alert">%s</div>' % html.escape(error)
    disabled = "disabled" if rate_limited else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>izgiv — Authenticate Session</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg:#06090e; --surface:#0d1219; --border:#334155; --border-muted:#1e293b;
      --text:#f1f5f9; --muted:#94a3b8; --cyan:#22d3ee; --cyan-ink:#041016;
    }}
    * {{ box-sizing:border-box; -webkit-font-smoothing:antialiased; }}
    html, body {{
      margin:0; min-height:100svh; background:var(--bg); color:var(--text);
      font-family:"Public Sans", system-ui, -apple-system, sans-serif;
    }}
    body {{
      display:flex; align-items:center; justify-content:center; padding:24px;
    }}
    button, input {{ font-family:inherit; }}
    button:not(:disabled) {{ cursor:pointer; }}
    button:disabled {{ cursor:not-allowed; opacity:0.55; }}
    input:focus-visible, button:focus-visible {{ outline:2px solid var(--cyan); outline-offset:2px; }}

    .card {{
      width:100%; max-width:410px; background:var(--surface); border:1px solid var(--border);
      border-radius:10px; padding:30px 28px;
    }}
    .reactor-wrap {{ display:flex; justify-content:center; margin-bottom:18px; }}
    .reactor-spin {{ transform-origin:50px 50px; animation: spin-slow 18s linear infinite; }}
    .reactor-rev {{ transform-origin:50px 50px; animation: spin-rev 12s linear infinite; }}
    @keyframes spin-slow {{ to {{ transform:rotate(360deg); }} }}
    @keyframes spin-rev {{ to {{ transform:rotate(-360deg); }} }}
    @media (prefers-reduced-motion: reduce) {{
      .reactor-spin, .reactor-rev {{ animation:none; }}
    }}

    h1 {{
      margin:0 0 6px; font-size:24px; font-weight:700; letter-spacing:-0.02em; text-align:center;
    }}
    .sub {{
      margin:0 0 22px; font-size:13.5px; color:var(--muted); line-height:1.5; text-align:center;
    }}
    label {{
      display:block; font-size:12px; font-weight:600; color:#cbd5e1; margin-bottom:7px;
    }}
    input[type="password"] {{
      width:100%; padding:11px 12px; border-radius:6px; border:1px solid #475569;
      background:var(--bg); color:var(--text); font-size:14px; margin-bottom:16px;
      font-family:"IBM Plex Mono", monospace;
    }}
    button[type="submit"] {{
      width:100%; padding:11px 16px; border-radius:6px; border:1px solid var(--cyan);
      background:var(--cyan); color:var(--cyan-ink); font-size:13.5px; font-weight:700;
      letter-spacing:0.03em; white-space:nowrap; transition: filter 0.15s ease, transform 0.1s ease;
    }}
    button[type="submit"]:hover:not(:disabled) {{ filter:brightness(1.08); }}
    button[type="submit"]:active:not(:disabled) {{ transform:scale(0.99); }}
    .err-box {{
      background:rgba(239,68,68,0.12); border:1px solid #ef4444;
      color:#fca5a5; padding:10px 12px; border-radius:6px; font-size:12.5px; margin-bottom:16px;
    }}
    .foot {{
      margin-top:16px; text-align:center; font-size:11px; color:var(--muted);
      font-family:"IBM Plex Mono", monospace;
    }}
  </style>
</head>
<body>
  <main>
    <form class="card" method="POST" action="./login">
      <div class="reactor-wrap" aria-hidden="true">
        <svg width="84" height="84" viewBox="0 0 100 100" fill="none">
          <circle cx="50" cy="50" r="42" stroke="#22d3ee" stroke-width="1.5" stroke-dasharray="10 6" class="reactor-spin" />
          <circle cx="50" cy="50" r="32" stroke="#475569" stroke-width="1.2" stroke-dasharray="4 5" class="reactor-rev" />
          <circle cx="50" cy="50" r="14" stroke="#22d3ee" stroke-width="2" />
          <circle cx="50" cy="50" r="5" fill="#22d3ee" />
        </svg>
      </div>
      <h1>izgiv</h1>
      <p class="sub">Enter your dashboard password to unlock voice control, background subagent tasks, and outbound approvals.</p>
      {err_block}
      <label for="pw">Dashboard password</label>
      <input id="pw" name="password" type="password" autocomplete="current-password" placeholder="Enter password" required autofocus {disabled} />
      <button type="submit" {disabled}>Initialize Session</button>
      <div class="foot">AUTO_SEND=0 &middot; FILE_ROOT jailed</div>
    </form>
  </main>
</body>
</html>"""


def render_dashboard_html():
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>izgiv — Voice &amp; Agent Console</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg:#06090e;
      --surface:#0d1219;
      --elev:#121923;
      --border:#1e293b;
      --border-ctl:#475569;
      --text:#f1f5f9;
      --sec:#cbd5e1;
      --muted:#94a3b8;
      --cyan:#22d3ee;
      --cyan-ink:#041016;
      --ok:#6ee7b7;
      --ok-border:#10b981;
      --warn:#fcd34d;
      --bad:#fca5a5;
      --bad-bg:#7f1d1d;
    }
    * { box-sizing:border-box; -webkit-font-smoothing:antialiased; }
    html, body {
      margin:0; min-height:100svh; background:var(--bg); color:var(--text);
      font-family:"Public Sans", system-ui, -apple-system, sans-serif;
      overflow-x:hidden;
    }
    .mono {
      font-family:"IBM Plex Mono", ui-monospace, monospace;
      font-variant-numeric:tabular-nums slashed-zero;
    }
    .sr-only {
      position:absolute; width:1px; height:1px; padding:0; margin:-1px;
      overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0;
    }
    button:not(:disabled), select:not(:disabled), summary, [role="tab"] { cursor:pointer; }
    button:disabled { cursor:not-allowed; opacity:0.5; }
    button:focus-visible, input:focus-visible, select:focus-visible, summary:focus-visible {
      outline:2px solid var(--cyan); outline-offset:2px;
    }

    /* Top Telemetry Header */
    .topbar {
      position:sticky; top:0; z-index:40;
      display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;
      padding:11px 20px; background:var(--surface); border-bottom:1px solid var(--border);
    }
    .brand { display:flex; align-items:center; gap:10px; }
    .state-dot {
      width:8px; height:8px; border-radius:50%; background:var(--muted); flex:0 0 8px;
    }
    .state-dot.ready { background:var(--ok-border); }
    .state-dot.live { background:var(--cyan); }
    .brand-title { font-size:14px; font-weight:700; letter-spacing:0.04em; color:var(--text); }
    .telemetry { display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
    .chip {
      display:inline-flex; align-items:center; gap:6px; font-size:11.5px; color:var(--sec);
      padding:4px 9px; border-radius:5px; border:1px solid var(--border); background:var(--bg);
      white-space:nowrap;
    }
    .chip.ok { border-color:rgba(16,185,129,0.55); color:var(--ok); }
    .chip.warn { border-color:rgba(245,158,11,0.55); color:var(--warn); }
    .chip.cyan { border-color:rgba(34,211,238,0.55); color:var(--cyan); }

    /* Buttons & Inputs */
    .btn {
      display:inline-flex; align-items:center; justify-content:center; gap:6px;
      padding:8px 12px; border-radius:6px; border:1px solid var(--border-ctl);
      background:var(--elev); color:var(--text); font-family:inherit; font-size:12.5px; font-weight:600;
      white-space:nowrap; transition:background 0.14s ease, border-color 0.14s ease;
    }
    .btn:hover:not(:disabled) { background:#1a2433; border-color:#64748b; }
    .btn:active:not(:disabled) { transform:translateY(1px); }
    .btn.primary { background:var(--cyan); border-color:var(--cyan); color:var(--cyan-ink); }
    .btn.primary:hover:not(:disabled) { filter:brightness(1.08); }
    .btn.danger { background:var(--bad-bg); border-color:#dc2626; color:#fee2e2; }
    .btn.danger:hover:not(:disabled) { background:#991b1b; }
    .btn.sm { padding:5px 10px; font-size:11.5px; }

    input[type="text"], select {
      background:var(--bg); border:1px solid var(--border-ctl); color:var(--text);
      border-radius:6px; padding:8px 10px; font-family:inherit; font-size:12.5px; min-height:34px;
    }

    /* Main Workspace Layout */
    .shell { max-width:1440px; margin:0 auto; padding:18px 20px 28px; display:flex; flex-direction:column; gap:16px; }
    .warn-banner {
      padding:10px 14px; border-radius:8px; border:1px solid #d97706;
      background:rgba(217,119,6,0.1); color:var(--warn); font-size:12.5px;
      display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;
    }
    .grid-main { display:grid; grid-template-columns:1.18fr 0.82fr; gap:16px; align-items:stretch; }
    @media (max-width:1040px) { .grid-main { grid-template-columns:1fr; } }

    .panel {
      background:var(--surface); border:1px solid var(--border); border-radius:10px;
      display:flex; flex-direction:column; overflow:hidden;
    }
    .panel-head {
      padding:12px 15px; border-bottom:1px solid var(--border);
      display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px;
    }
    .panel-title { font-size:13.5px; font-weight:700; color:var(--text); }
    .panel-sub { font-size:11.5px; color:var(--muted); margin-top:2px; }

    /* TheFriday Hero Audio Stage (single focused aura glow) */
    .voice-stage {
      padding:14px 16px; border-bottom:1px solid var(--border); background:var(--bg);
      display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap;
    }
    .stage-visual { display:flex; align-items:center; gap:14px; min-width:0; }
    #auraCanvas {
      width:140px; height:58px; display:block; border-radius:8px;
      background:#06090e; border:1px solid var(--border);
      box-shadow: 0 0 22px rgba(34, 211, 238, 0.14);
    }
    #auraCanvas.live {
      border-color:rgba(34, 211, 238, 0.55);
      box-shadow: 0 0 28px rgba(34, 211, 238, 0.28);
    }
    .stage-meta { display:flex; flex-direction:column; gap:5px; }
    .stage-title { font-size:12.5px; font-weight:600; color:var(--text); display:flex; align-items:center; gap:8px; }
    .mode-switch { display:inline-flex; gap:4px; }
    .mode-btn {
      background:transparent; border:1px solid var(--border); color:var(--muted);
      border-radius:4px; padding:2px 7px; font-size:10.5px; font-weight:600;
    }
    .mode-btn.active { border-color:var(--cyan); color:var(--cyan); background:rgba(34,211,238,0.08); }

    /* Transcript Feed (flattened rows, no stacked boxes) */
    .chat-feed {
      padding:12px 16px; height:250px; overflow-y:auto; display:flex; flex-direction:column; gap:10px;
      background:var(--bg);
    }
    .msg {
      padding:9px 12px; border-radius:6px; font-size:13px; line-height:1.5; max-width:92%;
    }
    .msg.agent {
      align-self:flex-start; background:var(--surface); border-left:2px solid var(--cyan);
      color:var(--text);
    }
    .msg.user {
      align-self:flex-end; background:var(--elev); border:1px solid var(--border-ctl);
      color:var(--text);
    }
    .msg-meta {
      font-size:10.5px; color:var(--muted); margin-top:5px; display:flex; flex-wrap:wrap; gap:10px;
    }

    .confirm-bar {
      margin:8px 14px 0; padding:10px 12px; border-radius:6px;
      background:rgba(217,119,6,0.12); border:1px solid #d97706;
      display:flex; align-items:center; justify-content:space-between; gap:10px; font-size:12.5px;
    }

    /* Floating TheFriday Control Dock (single glass accent per antislop dose cap) */
    .dock-wrap { padding:12px 14px; border-top:1px solid var(--border); background:var(--surface); }
    .control-dock {
      display:flex; flex-wrap:wrap; align-items:center; gap:8px;
      padding:8px 10px; border-radius:9px; border:1px solid var(--border-ctl);
      background:rgba(13, 18, 25, 0.85); backdrop-filter:blur(10px);
    }
    .control-dock input[type="text"] {
      flex:1 1 200px; min-width:0; border-color:transparent; background:transparent; padding:6px 6px;
    }
    .control-dock input[type="text"]:focus-visible { outline:none; }
    .control-dock:focus-within { border-color:var(--cyan); }

    /* Background Queue (flat hairline list, no card-inside-card nesting) */
    .task-form { padding:12px 14px; border-bottom:1px solid var(--border); display:flex; gap:8px; flex-wrap:wrap; }
    .task-form input[type="text"] { flex:1 1 140px; min-width:0; }
    .task-list { height:358px; overflow-y:auto; background:var(--bg); }
    .task-row {
      padding:12px 15px; border-bottom:1px solid var(--border);
      display:flex; flex-direction:column; gap:5px;
    }
    .task-top { display:flex; align-items:center; justify-content:space-between; gap:8px; }
    .st-pill {
      font-size:10px; font-weight:700; padding:2px 7px; border-radius:4px; text-transform:uppercase;
      letter-spacing:0.05em; border:1px solid transparent; white-space:nowrap;
    }
    .st-queued { border-color:#d97706; color:var(--warn); }
    .st-running { border-color:var(--cyan); color:var(--cyan); }
    .st-done { border-color:var(--ok-border); color:var(--ok); }
    .st-failed, .st-cancelled { border-color:#dc2626; color:var(--bad); }
    .task-result {
      font-size:12px; color:var(--sec); white-space:pre-wrap; line-height:1.45;
      padding-left:10px; border-left:2px solid var(--border); margin-top:2px;
    }
    details summary { font-size:11px; color:var(--muted); margin-top:2px; }
    pre {
      margin:6px 0 0; font-size:11px; overflow-x:auto; color:var(--sec);
      background:var(--surface); padding:8px; border-radius:6px; border:1px solid var(--border);
    }

    /* Operations Tabs */
    .tabs { display:flex; flex-wrap:wrap; gap:6px; }
    .tab {
      background:transparent; border:1px solid transparent; color:var(--muted);
      padding:6px 10px; border-radius:6px; font-size:12px; font-weight:600; white-space:nowrap;
    }
    .tab:hover { color:var(--text); background:rgba(255,255,255,0.04); }
    .tab.active { border-color:var(--cyan); color:var(--cyan); background:rgba(34,211,238,0.08); }
    .ops-body { min-height:220px; max-height:360px; overflow-y:auto; background:var(--bg); }
    .ops-row {
      padding:12px 16px; border-bottom:1px solid var(--border);
      display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px;
    }
    .ops-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(290px, 1fr)); gap:1px; background:var(--border); }
    .kv { padding:12px 16px; background:var(--bg); }
    .kv .k { font-size:11px; color:var(--muted); font-weight:600; }
    .kv .v { font-size:13px; color:var(--text); margin-top:4px; word-break:break-word; }
    .empty-state { padding:24px 16px; color:var(--muted); font-size:12.5px; line-height:1.5; }
    .empty-state strong { color:var(--sec); display:block; margin-bottom:4px; }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="state-dot" id="healthDot" aria-hidden="true"></span>
      <span class="brand-title">IZGIV</span>
      <span class="mono panel-sub" id="uptimeChip">uptime 0s</span>
    </div>

    <div class="telemetry">
      <span class="chip cyan mono" id="modelsChip">models: checking</span>
      <span class="chip mono" id="queueChip">tasks: 0 queued</span>
      <span class="chip mono" id="selfPingChip">self-ping: standby</span>
      <span class="chip mono" id="voiceChip">livekit: checking</span>
      <button type="button" class="btn sm" id="logoutBtn" style="display:none;" onclick="doLogout()">Lock</button>
    </div>
  </header>

  <main class="shell">
    <div id="authWarnBanner" class="warn-banner" style="display:none;" role="status">
      <span><strong>Unauthenticated Local Mode:</strong> Set <code>DASHBOARD_PASSWORD</code> before exposing publicly or deploying to Render.</span>
      <span class="mono">AUTO_SEND=0 &middot; FILE_ROOT jailed</span>
    </div>

    <div class="grid-main">
      <!-- Left: izgiv Voice & Live Session -->
      <section class="panel" aria-labelledby="voiceHeading">
        <div class="panel-head">
          <div>
            <h1 class="panel-title" id="voiceHeading" style="margin:0;">izgiv Voice &amp; Live Turn Console</h1>
            <div class="panel-sub">Real-time voice + text session decoupled from the background task worker</div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
            <label for="presetSelect" class="sr-only">System prompt preset</label>
            <select id="presetSelect">
              <option value="izgiv">Preset: izgiv</option>
              <option value="analyst">Preset: analyst</option>
              <option value="concise">Preset: concise</option>
            </select>
            <label for="voiceSelect" class="sr-only">Voice persona</label>
            <select id="voiceSelect">
              <option value="Aoede">Voice: Aoede</option>
              <option value="Puck">Voice: Puck</option>
              <option value="Charon">Voice: Charon</option>
              <option value="Kore">Voice: Kore</option>
              <option value="Fenrir">Voice: Fenrir</option>
            </select>
          </div>
        </div>

        <div class="voice-stage">
          <div class="stage-visual">
            <canvas id="auraCanvas" width="280" height="116" aria-label="Live audio visualizer"></canvas>
            <div class="stage-meta">
              <div class="stage-title">
                <span>Live Audio Stage</span>
                <span class="chip mono" id="voiceStateChip">standby</span>
              </div>
              <div class="mode-switch" role="group" aria-label="Visualizer style">
                <button type="button" class="mode-btn active" data-vmode="aura" onclick="setVizMode('aura')">Aura</button>
                <button type="button" class="mode-btn" data-vmode="bars" onclick="setVizMode('bars')">Wave</button>
                <button type="button" class="mode-btn" data-vmode="radial" onclick="setVizMode('radial')">Radial</button>
              </div>
            </div>
          </div>
          <div id="lkAudioMount" style="display:none;"></div>
        </div>

        <div class="chat-feed" id="chatFeed" role="log" aria-live="polite" aria-label="Conversation transcript">
          <div class="msg agent">
            Ready. Ask a question directly or queue a multi-step job for the background subagent — voice turns continue without waiting on background jobs.
            <div class="msg-meta mono"><span>policy: AUTO_SEND=0</span><span>shell: disabled</span><span>turn bridge: ready</span></div>
          </div>
        </div>

        <div id="confirmBar" class="confirm-bar" style="display:none;">
          <span id="confirmText">Pending confirmation</span>
          <div style="display:flex;gap:6px;">
            <button type="button" class="btn sm primary" onclick="sendTurn('yes')">Confirm</button>
            <button type="button" class="btn sm danger" onclick="sendTurn('cancel')">Cancel</button>
          </div>
        </div>

        <div class="dock-wrap">
          <form class="control-dock" onsubmit="event.preventDefault(); sendTurn();">
            <label for="turnInput" class="sr-only">Message to izgiv</label>
            <input id="turnInput" type="text" placeholder="Ask izgiv or say 'Queue research on...'" autocomplete="off" />
            <button type="button" class="btn sm" id="micBtn" onclick="toggleMic()">Mic</button>
            <button type="button" class="btn sm" id="ttsBtn" onclick="toggleTts()">TTS: Off</button>
            <button type="button" class="btn sm primary" id="callBtn" onclick="toggleVoiceCall()">Start Call</button>
            <button type="button" class="btn sm" id="muteBtn" style="display:none;" onclick="toggleCallMute()">Mute</button>
            <button type="submit" class="btn sm" id="sendTurnBtn">Send</button>
          </form>
        </div>
      </section>

      <!-- Right: Background Task Subagent Queue -->
      <section class="panel" aria-labelledby="queueHeading">
        <div class="panel-head">
          <div>
            <h2 class="panel-title" id="queueHeading" style="margin:0;">Background Subagent Queue</h2>
            <div class="panel-sub">Non-blocking worker thread running bounded loop.run() with persisted step traces</div>
          </div>
          <span class="mono panel-sub" id="workerStateLabel">worker: standby</span>
        </div>

        <form class="task-form" onsubmit="event.preventDefault(); enqueueNewTask();">
          <label for="taskTitle" class="sr-only">Task title</label>
          <input id="taskTitle" type="text" placeholder="Task title (optional)" style="max-width:170px;" />
          <label for="taskGoal" class="sr-only">Background task goal</label>
          <input id="taskGoal" type="text" placeholder="Describe background job to execute..." required />
          <button type="submit" class="btn primary sm" id="enqueueBtn">Queue Task</button>
        </form>

        <div class="task-list" id="taskList"></div>
      </section>
    </div>

    <!-- Bottom: Operations & Governance -->
    <section class="panel" aria-labelledby="opsHeading">
      <div class="panel-head">
        <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">
          <h2 class="panel-title" id="opsHeading" style="margin:0;">Operations &amp; Outbound Queue</h2>
          <div class="tabs" role="tablist" aria-label="Operations sections">
            <button type="button" role="tab" aria-selected="true" class="tab active" data-tab="drafts" onclick="switchTab('drafts')">Outbound Queue (<span id="draftCount">0</span>)</button>
            <button type="button" role="tab" aria-selected="false" class="tab" data-tab="jobs" onclick="switchTab('jobs')">Jobs &amp; Self-Ping</button>
            <button type="button" role="tab" aria-selected="false" class="tab" data-tab="workspace" onclick="switchTab('workspace')">Notes &amp; Files</button>
            <button type="button" role="tab" aria-selected="false" class="tab" data-tab="events" onclick="switchTab('events')">Audit Ledger</button>
            <button type="button" role="tab" aria-selected="false" class="tab" data-tab="render" onclick="switchTab('render')">Render Hosting</button>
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
    let vizMode = "aura";
    let ttsEnabled = false;
    let recog = null;
    let listening = false;
    let callActive = false;
    let callMuted = false;
    let lkRoom = null;
    let audioCtx = null;
    let audioStream = null;
    let analyser = null;
    let analyserBins = null;
    let vizPhase = 0;

    const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function esc(s) {
      return String(s ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c]));
    }

    function setVizMode(mode) {
      vizMode = mode;
      document.querySelectorAll(".mode-btn").forEach(b => b.classList.toggle("active", b.dataset.vmode === mode));
      drawVisualizerFrame(true);
    }

    function drawVisualizerFrame(forceOnce) {
      const c = document.getElementById("auraCanvas");
      if (!c) return;
      const ctx = c.getContext("2d");
      const w = c.width, h = c.height, cx = w / 2, cy = h / 2;

      let energy = 0;
      if (analyser && analyserBins) {
        analyser.getByteFrequencyData(analyserBins);
        let sum = 0;
        for (let i = 0; i < analyserBins.length; i++) sum += analyserBins[i];
        energy = sum / Math.max(1, analyserBins.length * 255);
      } else if (callActive && !callMuted) {
        energy = 0.22 + 0.1 * Math.sin(vizPhase * 3.1);
      }

      ctx.fillStyle = "#06090e";
      ctx.fillRect(0, 0, w, h);

      const glowAlpha = callActive ? (0.35 + energy * 0.55) : 0.18;
      if (vizMode === "aura") {
        // Concentric TheFriday-inspired cyan aura & arc-reactor core
        const rBase = 20 + energy * 24;
        const g = ctx.createRadialGradient(cx, cy, 4, cx, cy, rBase * 2.1);
        g.addColorStop(0, "rgba(34, 211, 238, " + (glowAlpha * 0.95).toFixed(2) + ")");
        g.addColorStop(0.55, "rgba(34, 211, 238, " + (glowAlpha * 0.3).toFixed(2) + ")");
        g.addColorStop(1, "rgba(6, 9, 14, 0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(cx, cy, rBase * 2.1, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = callActive ? "rgba(34, 211, 238, 0.85)" : "rgba(148, 163, 184, 0.45)";
        ctx.lineWidth = 1.6;
        ctx.setLineDash([8, 5]);
        ctx.beginPath();
        ctx.arc(cx, cy, rBase + 10, vizPhase, vizPhase + Math.PI * 1.65);
        ctx.stroke();

        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.arc(cx, cy, 10 + energy * 7, 0, Math.PI * 2);
        ctx.fillStyle = callActive ? "#22d3ee" : "#64748b";
        ctx.fill();
      } else if (vizMode === "bars") {
        const count = 16;
        const gap = 8;
        const barW = 5;
        const startX = cx - ((count * barW + (count - 1) * gap) / 2);
        for (let i = 0; i < count; i++) {
          const bin = analyserBins ? analyserBins[i % analyserBins.length] / 255 : (callActive ? (0.25 + 0.55 * Math.abs(Math.sin(vizPhase * 2 + i * 0.45))) : 0.08);
          const bh = Math.max(8, Math.round(bin * (h - 24)));
          const x = startX + i * (barW + gap);
          const y = cy - bh / 2;
          ctx.fillStyle = callActive ? "#22d3ee" : "#475569";
          ctx.beginPath();
          ctx.roundRect(x, y, barW, bh, 2);
          ctx.fill();
        }
      } else {
        const spokes = 24;
        for (let i = 0; i < spokes; i++) {
          const a = (i / spokes) * Math.PI * 2 + vizPhase * 0.4;
          const mag = analyserBins ? (analyserBins[i % analyserBins.length] / 255) : (callActive ? 0.35 : 0.1);
          const r1 = 16;
          const r2 = r1 + 8 + mag * 26;
          ctx.strokeStyle = callActive ? "#22d3ee" : "#64748b";
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
          ctx.lineTo(cx + Math.cos(a) * r2, cy + Math.sin(a) * r2);
          ctx.stroke();
        }
      }

      if (!REDUCED_MOTION && (callActive || listening || !forceOnce)) {
        vizPhase += callActive ? 0.05 : 0.012;
        requestAnimationFrame(() => drawVisualizerFrame(false));
      }
    }

    function appendMsg(who, text, meta) {
      const feed = document.getElementById("chatFeed");
      const div = document.createElement("div");
      div.className = "msg " + who;
      div.innerHTML = esc(text) + (meta ? '<div class="msg-meta mono">' + meta + '</div>' : "");
      feed.appendChild(div);
      feed.scrollTop = feed.scrollHeight;
    }

    function setVoiceUi(statusText, live) {
      const chip = document.getElementById("voiceStateChip");
      const canvas = document.getElementById("auraCanvas");
      const dot = document.getElementById("healthDot");
      const btn = document.getElementById("callBtn");
      const muteBtn = document.getElementById("muteBtn");
      if (chip) {
        chip.textContent = statusText;
        chip.className = "chip mono " + (live ? "cyan" : "");
      }
      if (canvas) canvas.classList.toggle("live", !!live);
      if (dot) dot.classList.toggle("live", !!live);
      if (btn) {
        btn.textContent = callActive ? "End Call" : "Start Call";
        btn.className = "btn sm " + (callActive ? "danger" : "primary");
      }
      if (muteBtn) {
        muteBtn.style.display = callActive ? "inline-flex" : "none";
        muteBtn.textContent = callMuted ? "Unmute" : "Mute";
      }
    }

    function stopAudioMeter() {
      if (audioStream) {
        audioStream.getTracks().forEach(t => t.stop());
        audioStream = null;
      }
      analyser = null;
      analyserBins = null;
    }

    function startAudioMeter(stream) {
      stopAudioMeter();
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC || !stream) return;
        audioCtx = audioCtx || new AC();
        const src = audioCtx.createMediaStreamSource(stream);
        analyser = audioCtx.createAnalyser();
        analyser.fftSize = 64;
        analyserBins = new Uint8Array(analyser.frequencyBinCount);
        src.connect(analyser);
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
      if (callActive) { await endVoiceCall(); return; }
      await startVoiceCall();
    }

    async function toggleCallMute() {
      if (!callActive) return;
      callMuted = !callMuted;
      if (lkRoom && lkRoom.localParticipant) {
        try { await lkRoom.localParticipant.setMicrophoneEnabled(!callMuted); } catch {}
      }
      setVoiceUi(callMuted ? "muted" : "livekit live", !callMuted);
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
      setVoiceUi("connecting", true);
      try {
        const r = await fetch("./api/voice/token", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ room: "izgiv-live", preset, voice }),
        });
        if (r.status === 401) { window.location.reload(); return; }
        const d = await r.json();
        if (!d.configured) {
          setVoiceUi("browser voice", true);
          ttsEnabled = true;
          document.getElementById("ttsBtn").textContent = "TTS: On";
          appendMsg("agent", "LiveKit keys are not set on this host — active in Browser Voice Loop (" + esc(voice) + "). Set LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET on Render for full-duplex WebRTC audio.", "<span>voice loop active</span>");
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
            if (msg.speech) appendMsg("agent", msg.speech, "<span>livekit &middot; " + esc(d.voice || voice) + "</span>");
            refreshState();
          } catch {}
        });
        room.on(LK.RoomEvent.Disconnected, () => {
          if (callActive) endVoiceCall();
        });

        await room.connect(d.url, d.token);
        await room.localParticipant.setMicrophoneEnabled(true);
        setVoiceUi("livekit · " + (d.voice || voice), true);
        appendMsg("agent", "Connected to LiveKit room " + d.room + " (voice: " + (d.voice || voice) + ", preset: " + (d.preset || preset) + "). Background tasks continue without interrupting speech.", "<span>webrtc live</span>");
      } catch (e) {
        appendMsg("agent", "Voice call failed: " + e.message, "");
        await endVoiceCall();
      }
    }

    function startContinuousSpeechLoop() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        appendMsg("agent", "Web SpeechRecognition is unavailable in this browser — type below or use LiveKit on Render.", "");
        return;
      }
      if (listening && recog) return;
      recog = new SR();
      recog.lang = "en-US";
      recog.interimResults = false;
      listening = true;
      document.getElementById("micBtn").textContent = "Listening";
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

    function toggleMic() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        appendMsg("agent", "Browser speech recognition is unavailable here — type below or click Start Call.", "");
        return;
      }
      if (listening && recog) { recog.stop(); return; }
      recog = new SR();
      recog.lang = "en-US";
      recog.interimResults = false;
      listening = true;
      document.getElementById("micBtn").textContent = "Listening";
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

    async function doLogout() {
      await fetch("./logout", { method: "POST" });
      window.location.reload();
    }

    function switchTab(t) {
      activeTab = t;
      document.querySelectorAll(".tab").forEach(b => {
        const sel = b.dataset.tab === t;
        b.classList.toggle("active", sel);
        b.setAttribute("aria-selected", sel ? "true" : "false");
      });
      renderOps();
    }

    function renderTasks() {
      const list = document.getElementById("taskList");
      const tasks = state?.tasks || [];
      if (!tasks.length) {
        list.innerHTML = '<div class="empty-state"><strong>No background tasks queued</strong>Enter a goal above or ask izgiv during a call to delegate long-running work.</div>';
        return;
      }
      list.innerHTML = tasks.map(t => {
        const cls = "st-" + (t.status || "queued");
        const canCancel = t.status === "queued";
        const body = t.result || t.error || (t.status === "running" ? "Background worker executing..." : "Waiting in queue...");
        return '<div class="task-row">' +
          '<div class="task-top">' +
            '<div style="min-width:0;"><span class="mono" style="color:var(--muted);font-size:11px;">#' + t.id + '</span> <strong style="font-size:13px;">' + esc(t.title || t.goal.slice(0, 60)) + '</strong></div>' +
            '<div style="display:flex;align-items:center;gap:6px;">' +
              '<span class="st-pill ' + cls + '">' + esc(t.status) + '</span>' +
              (canCancel ? '<button type="button" class="btn sm danger" onclick="cancelTask(' + t.id + ')">Cancel</button>' : '') +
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
          body.innerHTML = '<div class="empty-state"><strong>Outbound queue is clear</strong>No pending replies await approval. Run poll and think in Jobs &amp; Self-Ping to inspect inbox messages.</div>';
          return;
        }
        body.innerHTML = drafts.map(d => {
          const pend = d.status === "pending";
          return '<div class="ops-row">' +
            '<div style="flex:1;min-width:240px;">' +
              '<div style="font-size:12px;margin-bottom:4px;"><span class="mono" style="color:var(--muted);">#' + d.id + '</span> <span class="st-pill st-' + (pend ? "queued" : "done") + '">' + esc(d.status) + '</span> <span class="panel-sub">thread ' + esc(d.message_id) + '</span></div>' +
              '<div style="font-size:13px;">' + esc(d.text) + '</div>' +
            '</div>' +
            (pend ? '<div style="display:flex;gap:6px;"><button type="button" class="btn sm primary" onclick="approveDraft(' + d.id + ')">Approve &amp; Send</button><button type="button" class="btn sm danger" onclick="dismissDraft(' + d.id + ')">Dismiss</button></div>' : '') +
          '</div>';
        }).join("");
      } else if (activeTab === "jobs") {
        const sp = state.self_ping || {};
        const jobs = state.jobs || [];
        body.innerHTML =
          '<div class="ops-row">' +
            '<div>' +
              '<strong>Render Self-Ping Keeper</strong> ' +
              '<span class="chip ' + (sp.enabled ? "ok" : "warn") + ' mono">' + (sp.enabled ? "ACTIVE" : "SET RENDER_EXTERNAL_URL / SELF_PING_URL") + '</span>' +
              '<div class="panel-sub mono" style="margin-top:4px;">target: ' + esc(sp.target || "(none configured)") + ' &middot; interval: ' + (sp.interval_s || 600) + 's &middot; pings: ' + (sp.pings || 0) + (sp.last_status ? ' &middot; last HTTP ' + sp.last_status : '') + '</div>' +
            '</div>' +
            '<button type="button" class="btn sm" onclick="triggerPing()">Ping Now</button>' +
          '</div>' +
          jobs.map(j =>
            '<div class="ops-row">' +
              '<div><strong>' + esc(j.name) + '</strong> <span class="panel-sub">(' + esc(j.payload) + ')</span><div class="panel-sub mono">every ' + esc(j.every_s) + 's &middot; last: ' + esc(j.last_run || "never") + ' &middot; next: ' + esc(j.next_run || "-") + '</div></div>' +
              '<button type="button" class="btn sm" data-job="' + esc(j.name) + '" onclick="runJobNow(this.dataset.job)">Run Now</button>' +
            '</div>'
          ).join("");
      } else if (activeTab === "workspace") {
        const notes = state.notes || [];
        const files = state.files || [];
        body.innerHTML =
          '<form style="padding:12px 16px;border-bottom:1px solid var(--border);display:flex;gap:8px;" onsubmit="event.preventDefault(); addNoteSubmit();">' +
            '<label for="newNoteInput" class="sr-only">Persistent memory note</label>' +
            '<input id="newNoteInput" type="text" style="flex:1;" placeholder="Save a persistent note into izgiv memory..." />' +
            '<button type="submit" class="btn primary sm">Save Note</button>' +
          '</form>' +
          '<div class="ops-grid">' +
            '<div class="kv"><div class="k">MEMORY NOTES (' + notes.length + ')</div>' +
              (notes.map(n => '<div style="margin-top:8px;"><span class="mono panel-sub">' + esc(n.ts) + '</span><div class="v">' + esc(n.text) + '</div></div>').join("") || '<div class="v panel-sub">No memory notes saved yet. Add one above.</div>') +
            '</div>' +
            '<div class="kv"><div class="k">JAILED WORKSPACE FILES (FILE_ROOT)</div>' +
              (files.map(f => '<div class="v mono" style="margin-top:6px;">' + esc(f) + '</div>').join("") || '<div class="v panel-sub">No workspace files created yet.</div>') +
            '</div>' +
          '</div>';
      } else if (activeTab === "events") {
        const ev = state.events || [];
        body.innerHTML = ev.map(e =>
          '<div class="ops-row" style="padding:8px 16px;">' +
            '<div style="font-size:12px;"><span class="chip cyan mono">' + esc(e.kind) + '</span> <span style="margin-left:8px;">' + esc(e.detail) + '</span></div>' +
            '<span class="mono panel-sub">' + esc(e.ts) + '</span>' +
          '</div>'
        ).join("") || '<div class="empty-state"><strong>No audit entries yet</strong>Activity from voice turns, queued tasks, and pings appears here.</div>';
      } else if (activeTab === "render") {
        const rd = state.render || {};
        const items = [
          ["Auth / Password Lock", rd.auth_enabled ? "Protected (DASHBOARD_PASSWORD / AUTH_TOKEN active)" : "OPEN — set DASHBOARD_PASSWORD on Render"],
          ["Bind & Port", rd.bind + ":" + rd.port + " (auto-reads Render $PORT)"],
          ["External Self-Ping", rd.self_ping_target ? "Active (" + rd.self_ping_target + ")" : "Unset — Render sets RENDER_EXTERNAL_URL automatically on web deploy"],
          ["LiveKit Realtime Voice", rd.livekit_configured ? "Configured (" + rd.livekit_url + ")" : "Not set (Browser Voice Loop works without LiveKit)"],
          ["SQLite Persistence", rd.db_path + " — Warning: Render Free disk resets on deploy unless mounted on Persistent Disk"],
          ["512 MB Free RAM Fit", "Core + Task Queue + Self-Ping (~45 MB) & Gemini LiveKit worker fit under 512 MB when Chromium is left off"],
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
        document.getElementById("healthDot").classList.add("ready");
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

    drawVisualizerFrame(false);
    refreshState();
    setInterval(refreshState, 3000);
  </script>
</body>
</html>"""
