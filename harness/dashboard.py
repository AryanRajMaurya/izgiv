"""TheFriday HUD & WebGL Aura Command UI ported cleanly into izgiv with anti-slop precision."""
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
  <title>izgiv — Initialize System</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg:#04060a; --surface:#0a0f17; --border:#1e293b; --border-ctl:#475569;
      --text:#f1f5f9; --muted:#94a3b8; --cyan:#22d3ee; --cyan-ink:#041016;
    }}
    * {{ box-sizing:border-box; -webkit-font-smoothing:antialiased; }}
    html, body {{
      margin:0; min-height:100svh; background:var(--bg); color:var(--text);
      font-family:"Public Sans", system-ui, sans-serif; overflow-x:hidden;
    }}
    body {{
      display:flex; flex-direction:column; align-items:center; justify-content:center;
      padding:24px; position:relative;
    }}
    .mono {{ font-family:"IBM Plex Mono", ui-monospace, monospace; font-variant-numeric:tabular-nums slashed-zero; }}
    button:not(:disabled) {{ cursor:pointer; }}
    button:disabled {{ cursor:not-allowed; opacity:0.55; }}
    input:focus-visible, button:focus-visible {{ outline:2px solid var(--cyan); outline-offset:2px; }}

    /* TheFriday HUD orbital background rings */
    .hud-bg {{
      position:fixed; inset:0; pointer-events:none; display:flex; align-items:center; justify-content:center;
      background-image: radial-gradient(circle at 1px 1px, rgba(34,211,238,0.06) 1px, transparent 0);
      background-size:40px 40px;
    }}
    .hud-ring-outer {{
      position:absolute; width:min(540px, 88vw); height:min(540px, 88vw); border-radius:50%;
      border:1px solid rgba(216,121,48,0.22);
    }}
    .hud-ring-dash {{
      position:absolute; width:min(410px, 70vw); height:min(410px, 70vw); border-radius:50%;
      border:1px dashed rgba(34,211,238,0.22); animation: spin-cw 28s linear infinite;
    }}
    .reactor-cw {{ transform-origin:60px 60px; animation: spin-cw 16s linear infinite; }}
    .reactor-ccw {{ transform-origin:60px 60px; animation: spin-ccw 11s linear infinite; }}
    @keyframes spin-cw {{ to {{ transform:rotate(360deg); }} }}
    @keyframes spin-ccw {{ to {{ transform:rotate(-360deg); }} }}
    @media (prefers-reduced-motion: reduce) {{
      .hud-ring-dash, .reactor-cw, .reactor-ccw {{ animation:none; }}
    }}

    .stage {{
      position:relative; z-index:2; width:100%; max-width:380px;
      display:flex; flex-direction:column; align-items:center; text-align:center;
    }}
    .reactor {{ margin-bottom:20px; filter: drop-shadow(0 0 18px rgba(34,211,238,0.4)); }}
    h1 {{
      margin:0; font-size:46px; font-weight:700; letter-spacing:0.08em; line-height:1;
      text-transform:uppercase; display:flex; align-items:baseline; gap:10px;
    }}
    .ver {{ font-size:15px; font-weight:600; color:var(--cyan); letter-spacing:0.05em; }}
    .subtitle {{
      margin:10px 0 26px; font-size:13px; color:var(--muted); letter-spacing:0.06em; text-transform:uppercase;
    }}

    .auth-box {{
      width:100%; background:rgba(10,15,23,0.92); border:1px solid var(--border);
      border-radius:10px; padding:20px; text-align:left;
    }}
    label {{ display:block; font-size:12px; font-weight:600; color:#cbd5e1; margin-bottom:7px; }}
    input[type="password"] {{
      width:100%; padding:11px 12px; border-radius:6px; border:1px solid var(--border-ctl);
      background:var(--bg); color:var(--text); font-size:14px; margin-bottom:14px;
    }}
    .init-btn {{
      width:100%; height:46px; border-radius:6px; border:1px solid var(--cyan);
      background:rgba(34,211,238,0.1); color:var(--cyan);
      font-size:12.5px; font-weight:700; letter-spacing:0.14em; text-transform:uppercase;
      display:flex; align-items:center; justify-content:center; gap:10px; white-space:nowrap;
      transition: background 0.16s ease, color 0.16s ease, transform 0.1s ease;
    }}
    .init-btn:hover:not(:disabled) {{ background:var(--cyan); color:var(--cyan-ink); }}
    .init-btn:active:not(:disabled) {{ transform:scale(0.985); }}
    .err-box {{
      background:rgba(239,68,68,0.12); border:1px solid #ef4444;
      color:#fca5a5; padding:9px 11px; border-radius:6px; font-size:12.5px; margin-bottom:14px;
    }}
    .footer-link {{
      position:fixed; bottom:20px; left:0; right:0; text-align:center;
      font-size:10.5px; color:var(--muted); letter-spacing:0.18em; text-transform:uppercase;
      pointer-events:none;
    }}
  </style>
</head>
<body>
  <div class="hud-bg" aria-hidden="true">
    <div class="hud-ring-outer"></div>
    <div class="hud-ring-dash"></div>
  </div>

  <main class="stage">
    <div class="reactor" aria-hidden="true">
      <svg width="96" height="96" viewBox="0 0 120 120" fill="none">
        <circle cx="60" cy="60" r="50" stroke="#22d3ee" stroke-width="2" stroke-dasharray="10 6" class="reactor-cw" />
        <circle cx="60" cy="60" r="39" stroke="#64748b" stroke-width="1.2" stroke-dasharray="5 5" class="reactor-ccw" />
        <path d="M60 20V30M60 90V100M20 60H30M90 60H100M31.7 31.7L38.8 38.8M81.2 81.2L88.3 88.3M31.7 88.3L38.8 81.2M81.2 31.7L88.3 38.8" stroke="#22d3ee" stroke-width="2" />
        <circle cx="60" cy="60" r="14" fill="#22d3ee" />
      </svg>
    </div>

    <h1><span>izgiv</span><span class="ver mono">v2.0</span></h1>
    <p class="subtitle mono">Systems Ready &middot; Voice &amp; Background Runtime</p>

    <form class="auth-box" method="POST" action="./login">
      {err_block}
      <label for="pw">Dashboard password</label>
      <input id="pw" name="password" type="password" class="mono" autocomplete="current-password" placeholder="Enter password" required autofocus {disabled} />
      <button type="submit" class="init-btn mono" {disabled}>
        <span style="width:7px;height:7px;border-radius:50%;background:currentColor;"></span>
        <span>Initialize System</span>
      </button>
    </form>
  </main>

  <div class="footer-link mono">AUTO_SEND=0 &middot; FILE_ROOT JAILED</div>
</body>
</html>"""


def render_dashboard_html():
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>izgiv — HUD Voice Console</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg:#04060a;
      --surface:#0a0f17;
      --elev:#111824;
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
      --bad-bg:#451218;
      --bad-border:#dc2626;
    }
    * { box-sizing:border-box; -webkit-font-smoothing:antialiased; }
    html, body {
      margin:0; width:100%; height:100svh; background:var(--bg); color:var(--text);
      font-family:"Public Sans", system-ui, -apple-system, sans-serif;
      overflow:hidden;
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

    /* Full-Viewport TheFriday HUD Arena */
    .hud-shell {
      position:relative; width:100%; height:100svh; display:flex; flex-direction:column;
      background-image: radial-gradient(circle at 1px 1px, rgba(34,211,238,0.05) 1px, transparent 0);
      background-size:40px 40px;
      overflow:hidden;
    }
    .hud-orbit {
      position:absolute; left:50%; top:46%; transform:translate(-50%,-50%);
      width:min(540px, 86vw); height:min(540px, 86vw); border-radius:50%;
      border:1px solid rgba(34,211,238,0.07); pointer-events:none;
    }
    .hud-orbit-inner {
      position:absolute; left:50%; top:46%; transform:translate(-50%,-50%);
      width:min(380px, 64vw); height:min(380px, 64vw); border-radius:50%;
      border:1px dashed rgba(216,121,48,0.12); pointer-events:none;
      animation: orbit-spin 42s linear infinite;
    }
    @keyframes orbit-spin { from { transform:translate(-50%,-50%) rotate(0deg); } to { transform:translate(-50%,-50%) rotate(360deg); } }
    @media (prefers-reduced-motion: reduce) { .hud-orbit-inner { animation:none; } }

    /* Top HUD Corner Telemetry (TheFriday Top-Left + Top-Right Callouts) */
    .hud-top {
      position:relative; z-index:20;
      display:flex; flex-wrap:wrap; align-items:flex-start; justify-content:space-between; gap:12px;
      padding:16px 22px 8px;
    }
    .hud-status { display:flex; align-items:center; gap:10px; }
    .status-dot { width:9px; height:9px; border-radius:50%; background:var(--muted); flex:0 0 9px; }
    .status-dot.ready { background:var(--ok-border); }
    .status-dot.live { background:var(--cyan); }
    .hud-kicker { font-size:10px; font-weight:700; letter-spacing:0.12em; color:var(--cyan); text-transform:uppercase; }
    .hud-online { font-size:12px; font-weight:700; letter-spacing:0.06em; color:var(--text); margin-top:1px; }
    .hud-chips { display:flex; flex-wrap:wrap; align-items:center; gap:6px; margin-left:8px; }
    .chip {
      font-size:11px; color:var(--sec); padding:3px 8px; border-radius:4px;
      border:1px solid var(--border); background:rgba(10,15,23,0.85); white-space:nowrap;
    }
    .chip.ok { border-color:rgba(16,185,129,0.5); color:var(--ok); }
    .chip.warn { border-color:rgba(217,119,6,0.5); color:var(--warn); }
    .chip.cyan { border-color:rgba(34,211,238,0.5); color:var(--cyan); }

    .hud-right { display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
    .btn {
      display:inline-flex; align-items:center; justify-content:center; gap:6px;
      padding:7px 11px; border-radius:7px; border:1px solid var(--border-ctl);
      background:var(--surface); color:var(--text); font-family:inherit; font-size:12px; font-weight:600;
      white-space:nowrap; transition:background 0.14s ease, border-color 0.14s ease;
    }
    .btn:hover:not(:disabled) { background:#151f2e; border-color:#64748b; }
    .btn.active { border-color:var(--cyan); color:var(--cyan); background:rgba(34,211,238,0.1); }
    .btn.primary { background:var(--cyan); border-color:var(--cyan); color:var(--cyan-ink); font-weight:700; }
    .btn.primary:hover:not(:disabled) { filter:brightness(1.08); }
    .btn.end-call {
      background:var(--bad-bg); border-color:var(--bad-border); color:#fee2e2;
      font-weight:700; letter-spacing:0.06em; text-transform:uppercase;
    }
    .btn.end-call:hover:not(:disabled) { background:#7f1d1d; }
    .btn.sm { padding:5px 9px; font-size:11px; }

    select, input[type="text"] {
      background:var(--surface); border:1px solid var(--border-ctl); color:var(--text);
      border-radius:7px; padding:6px 9px; font-family:inherit; font-size:12px; min-height:32px;
    }

    .warn-bar {
      position:relative; z-index:20; margin:0 22px; padding:6px 12px; border-radius:6px;
      border:1px solid #d97706; background:rgba(217,119,6,0.1); color:var(--warn);
      font-size:11.5px; display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap;
    }

    /* Center Stage: Giant TheFriday Aura / Bar Visualizer + Toggleable Chat Stream */
    .hud-center {
      position:relative; z-index:10; flex:1; min-height:0;
      display:flex; flex-direction:column; align-items:center; justify-content:center;
      padding:8px 18px;
    }
    .viz-frame {
      position:relative; display:flex; flex-direction:column; align-items:center; justify-content:center;
      transition: transform 0.28s ease;
    }
    .hud-center.chat-open .viz-frame { transform:scale(0.68); margin-top:-8px; margin-bottom:-24px; }
    #auraCanvas {
      width:min(320px, 40svh); height:min(320px, 40svh); display:block;
      aspect-ratio:1 / 1; filter: drop-shadow(0 0 32px rgba(34, 211, 238, 0.22));
    }
    #barStage {
      display:none; width:min(320px, 74vw); height:min(220px, 28svh);
      align-items:center; justify-content:center; gap:18px;
    }
    #barStage.show { display:flex; }
    .hero-bar {
      width:28px; height:42px; border-radius:999px; background:#f8fafc;
      box-shadow: 0 0 22px rgba(248, 250, 252, 0.28);
      transition: height 0.08s linear, opacity 0.15s ease;
    }
    .stage-caption {
      margin-top:4px; font-size:11px; letter-spacing:0.2em; text-transform:uppercase;
      color:var(--cyan); text-align:center;
    }

    /* Transcript Stream (overlays middle calmly when chat is toggled open, matching AgentSessionView_01) */
    .chat-overlay {
      display:none; width:100%; max-width:720px; flex:1; min-height:0;
      overflow-y:auto; padding:8px 12px; margin-top:6px;
      flex-direction:column; gap:10px;
    }
    .hud-center.chat-open .chat-overlay { display:flex; }
    .msg { padding:10px 14px; border-radius:8px; font-size:13px; line-height:1.5; max-width:90%; }
    .msg.agent {
      align-self:flex-start; background:rgba(10,15,23,0.92);
      border-left:2px solid var(--cyan); color:var(--text);
    }
    .msg.user {
      align-self:flex-end; background:rgba(17,24,36,0.92);
      border:1px solid var(--border-ctl); color:var(--text);
    }
    .msg-meta { font-size:10.5px; color:var(--muted); margin-top:4px; display:flex; flex-wrap:wrap; gap:10px; }

    .confirm-bar {
      width:100%; max-width:720px; margin:6px auto 0; padding:8px 12px; border-radius:7px;
      background:rgba(217,119,6,0.14); border:1px solid #d97706;
      display:flex; align-items:center; justify-content:space-between; gap:10px; font-size:12px;
    }

    /* Bottom TheFriday Control Dock (Single glass surface per antislop dose cap) */
    .dock-region {
      position:relative; z-index:25; padding:0 18px 18px;
      display:flex; flex-direction:column; align-items:center; gap:8px;
    }
    .pre-hint {
      font-size:10.5px; font-weight:700; letter-spacing:0.22em; text-transform:uppercase;
      color:var(--muted); text-align:center;
    }
    .control-dock {
      width:100%; max-width:920px;
      display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px;
      padding:9px 12px; border-radius:14px; border:1px solid rgba(34,211,238,0.28);
      background:rgba(10, 15, 23, 0.86); backdrop-filter:blur(12px);
      box-shadow: 0 -8px 32px rgba(0, 0, 0, 0.55);
    }
    .dock-group { display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
    .dock-input-form {
      flex:1 1 220px; display:flex; align-items:center; gap:6px; min-width:0;
    }
    .dock-input-form input[type="text"] {
      flex:1; min-width:0; background:var(--bg); border:1px solid var(--border-ctl);
    }

    /* Slide-Over Drawers for Background Queue & Operations Governance */
    .drawer-backdrop {
      display:none; position:fixed; inset:0; z-index:50; background:rgba(4,6,10,0.68);
    }
    .drawer-backdrop.open { display:block; }
    .drawer {
      position:fixed; top:0; right:0; bottom:0; width:min(540px, 96vw); z-index:60;
      background:var(--surface); border-left:1px solid var(--border-ctl);
      display:flex; flex-direction:column;
      transform:translateX(100%); transition:transform 0.22s ease;
    }
    .drawer.open { transform:translateX(0); }
    @media (prefers-reduced-motion: reduce) { .drawer { transition:none; } }
    .drawer-head {
      padding:14px 16px; border-bottom:1px solid var(--border);
      display:flex; align-items:center; justify-content:space-between; gap:10px;
    }
    .drawer-body { flex:1; min-height:0; overflow-y:auto; background:var(--bg); }
    .task-form { padding:12px 16px; border-bottom:1px solid var(--border); background:var(--surface); display:flex; gap:8px; flex-wrap:wrap; }
    .task-form input { flex:1 1 140px; min-width:0; }
    .row-item { padding:12px 16px; border-bottom:1px solid var(--border); display:flex; flex-direction:column; gap:5px; }
    .row-flex {
      padding:12px 16px; border-bottom:1px solid var(--border);
      display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px;
    }
    .st-pill {
      font-size:10px; font-weight:700; padding:2px 7px; border-radius:4px; text-transform:uppercase;
      letter-spacing:0.05em; border:1px solid transparent; white-space:nowrap;
    }
    .st-queued { border-color:#d97706; color:var(--warn); }
    .st-running { border-color:var(--cyan); color:var(--cyan); }
    .st-done { border-color:var(--ok-border); color:var(--ok); }
    .st-failed, .st-cancelled { border-color:#dc2626; color:var(--bad); }
    .task-result { font-size:12px; color:var(--sec); white-space:pre-wrap; padding-left:10px; border-left:2px solid var(--border); }
    .tabs { display:flex; flex-wrap:wrap; gap:6px; padding:10px 16px; border-bottom:1px solid var(--border); background:var(--surface); }
    .tab {
      background:transparent; border:1px solid transparent; color:var(--muted);
      padding:5px 9px; border-radius:6px; font-size:11.5px; font-weight:600; white-space:nowrap;
    }
    .tab.active { border-color:var(--cyan); color:var(--cyan); background:rgba(34,211,238,0.08); }
    .kv { padding:12px 16px; border-bottom:1px solid var(--border); }
    .kv .k { font-size:11px; color:var(--muted); font-weight:600; }
    .kv .v { font-size:13px; color:var(--text); margin-top:4px; word-break:break-word; }
    .empty-state { padding:24px 16px; color:var(--muted); font-size:12.5px; line-height:1.5; }
    .empty-state strong { color:var(--sec); display:block; margin-bottom:4px; }
    details summary { font-size:11px; color:var(--muted); }
    pre { margin:6px 0 0; font-size:11px; overflow-x:auto; color:var(--sec); background:var(--surface); padding:8px; border-radius:6px; border:1px solid var(--border); }

    @media (max-width:760px) {
      .hud-top { padding:12px 14px 4px; }
      .hud-chips { display:none; }
      .dock-region { padding:0 10px 12px; }
      .control-dock { padding:8px 10px; border-radius:12px; }
    }
  </style>
</head>
<body>
  <div class="hud-shell">
    <div class="hud-orbit" aria-hidden="true"></div>
    <div class="hud-orbit-inner" aria-hidden="true"></div>

    <!-- Top Corner HUD Status + Drawer Triggers -->
    <header class="hud-top">
      <div class="hud-status">
        <span class="status-dot" id="healthDot" aria-hidden="true"></span>
        <div>
          <div class="hud-kicker mono">izgiv Status</div>
          <div class="hud-online mono" id="hudStatusText">SYSTEMS ONLINE</div>
        </div>
        <div class="hud-chips">
          <span class="chip cyan mono" id="modelsChip">models: checking</span>
          <span class="chip mono" id="selfPingChip">self-ping: standby</span>
          <span class="chip mono" id="voiceChip">livekit: checking</span>
          <span class="chip mono" id="uptimeChip">0s</span>
        </div>
      </div>

      <div class="hud-right">
        <button type="button" class="btn sm" id="tasksBtn" onclick="openDrawer('tasks')">
          <span>Tasks</span>
          <span class="chip mono" id="queueCountBadge" style="padding:1px 6px;">0</span>
        </button>
        <button type="button" class="btn sm" id="opsBtn" onclick="openDrawer('ops')">
          <span>Ops &amp; Render</span>
          <span class="chip mono" id="draftCount" style="padding:1px 6px;">0</span>
        </button>
        <button type="button" class="btn sm" id="logoutBtn" style="display:none;" onclick="doLogout()">Lock</button>
      </div>
    </header>

    <div id="authWarnBanner" class="warn-bar" style="display:none;" role="status">
      <span><strong>Unauthenticated Local Mode:</strong> Set <code>DASHBOARD_PASSWORD</code> before deploying to Render.</span>
      <span class="mono">AUTO_SEND=0 &middot; FILE_ROOT jailed</span>
    </div>

    <!-- Main Focal Stage: Giant WebGL Aura / 5-Bar Equalizer + Toggleable Transcript -->
    <main class="hud-center" id="hudCenter">
      <h1 class="sr-only">izgiv Voice &amp; Agent Command Console</h1>
      <div class="viz-frame">
        <canvas id="auraCanvas" width="380" height="380" aria-label="izgiv live audio aura visualizer"></canvas>
        <div id="barStage" aria-label="izgiv 5-bar voice equalizer">
          <div class="hero-bar"></div>
          <div class="hero-bar"></div>
          <div class="hero-bar"></div>
          <div class="hero-bar"></div>
          <div class="hero-bar"></div>
        </div>
        <div class="stage-caption mono" id="voiceStateChip">standby</div>
      </div>

      <div class="chat-overlay" id="chatFeed" role="log" aria-live="polite" aria-label="Conversation transcript">
        <div class="msg agent">
          Systems online. Speak via Start Call or type below — queued background tasks execute independently without blocking voice turns.
          <div class="msg-meta mono"><span>policy: AUTO_SEND=0</span><span>shell: disabled</span><span>turn bridge: ready</span></div>
        </div>
      </div>

      <div id="confirmBar" class="confirm-bar" style="display:none;">
        <span id="confirmText">Pending confirmation</span>
        <div style="display:flex;gap:6px;">
          <button type="button" class="btn sm primary" onclick="sendTurn('yes')">Confirm</button>
          <button type="button" class="btn sm end-call" onclick="sendTurn('cancel')">Cancel</button>
        </div>
      </div>
      <div id="lkAudioMount" style="display:none;"></div>
    </main>

    <!-- Bottom TheFriday Control Bar Dock -->
    <footer class="dock-region">
      <div class="pre-hint mono" id="preHint">izgiv is listening &mdash; ask a question or delegate a background task</div>
      <div class="control-dock">
        <div class="dock-group">
          <button type="button" class="btn sm" id="micBtn" onclick="toggleMic()">Mic</button>
          <button type="button" class="btn sm" id="muteBtn" style="display:none;" onclick="toggleCallMute()">Mute</button>
          <button type="button" class="btn sm" id="ttsBtn" onclick="toggleTts()">TTS: Off</button>
          <button type="button" class="btn sm" id="chatToggleBtn" aria-expanded="false" onclick="toggleChat()">Transcript</button>
        </div>

        <form class="dock-input-form" onsubmit="event.preventDefault(); sendTurn();">
          <label for="turnInput" class="sr-only">Message to izgiv</label>
          <input id="turnInput" type="text" placeholder="Ask izgiv or say 'Queue research on...'" autocomplete="off" />
          <button type="submit" class="btn sm" id="sendTurnBtn">Send</button>
        </form>

        <div class="dock-group">
          <label for="vizSelect" class="sr-only">Visualizer style</label>
          <select id="vizSelect" onchange="setVizMode(this.value)">
            <option value="aura">Viz: Aura</option>
            <option value="bars">Viz: Bars</option>
            <option value="radial">Viz: Radial</option>
          </select>
          <label for="presetSelect" class="sr-only">System prompt preset</label>
          <select id="presetSelect">
            <option value="izgiv">Preset: izgiv</option>
            <option value="analyst">Preset: analyst</option>
            <option value="concise">Preset: concise</option>
          </select>
          <label for="voiceSelect" class="sr-only">Voice persona</label>
          <select id="voiceSelect">
            <option value="Aoede">Aoede</option>
            <option value="Puck">Puck</option>
            <option value="Charon">Charon</option>
            <option value="Kore">Kore</option>
            <option value="Fenrir">Fenrir</option>
          </select>
          <button type="button" class="btn sm primary" id="callBtn" onclick="toggleVoiceCall()">Start Call</button>
        </div>
      </div>
    </footer>
  </div>

  <!-- Slide-Over Drawer: Background Subagent Queue OR Operations Governance -->
  <div class="drawer-backdrop" id="drawerBackdrop" onclick="closeDrawer()"></div>
  <aside class="drawer" id="sideDrawer" role="dialog" aria-modal="true" aria-labelledby="drawerTitle">
    <div class="drawer-head">
      <div>
        <div class="hud-online" id="drawerTitle">Background Subagent Queue</div>
        <div class="mono" style="font-size:11px;color:var(--muted);" id="drawerSub">Non-blocking worker thread</div>
      </div>
      <div style="display:flex;gap:6px;align-items:center;">
        <button type="button" class="btn sm" onclick="refreshState()">Refresh</button>
        <button type="button" class="btn sm" onclick="closeDrawer()">Close</button>
      </div>
    </div>

    <div id="tasksDrawerPane" style="display:none;flex-direction:column;flex:1;min-height:0;">
      <form class="task-form" onsubmit="event.preventDefault(); enqueueNewTask();">
        <label for="taskTitle" class="sr-only">Task title</label>
        <input id="taskTitle" type="text" placeholder="Task title (optional)" style="max-width:155px;" />
        <label for="taskGoal" class="sr-only">Background task goal</label>
        <input id="taskGoal" type="text" placeholder="Describe background job to execute..." required />
        <button type="submit" class="btn primary sm" id="enqueueBtn">Queue Task</button>
      </form>
      <div class="drawer-body" id="taskList"></div>
    </div>

    <div id="opsDrawerPane" style="display:none;flex-direction:column;flex:1;min-height:0;">
      <div class="tabs" role="tablist" aria-label="Operations sections">
        <button type="button" role="tab" aria-selected="true" class="tab active" data-tab="drafts" onclick="switchTab('drafts')">Outbound (<span id="opsDraftCount">0</span>)</button>
        <button type="button" role="tab" aria-selected="false" class="tab" data-tab="jobs" onclick="switchTab('jobs')">Jobs &amp; Self-Ping</button>
        <button type="button" role="tab" aria-selected="false" class="tab" data-tab="workspace" onclick="switchTab('workspace')">Notes &amp; Files</button>
        <button type="button" role="tab" aria-selected="false" class="tab" data-tab="events" onclick="switchTab('events')">Audit</button>
        <button type="button" role="tab" aria-selected="false" class="tab" data-tab="render" onclick="switchTab('render')">Render</button>
      </div>
      <div class="drawer-body" id="opsBody"></div>
    </div>
  </aside>

  <script>
    let state = null;
    let activeDrawer = null;
    let lastDrawerTrigger = null;
    let activeTab = "drafts";
    let vizMode = "aura";
    let chatOpen = false;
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

    // WebGL Aura Shader ported cleanly from TheFriday/agent-audio-visualizer-aura.tsx
    let gl = null;
    let glProg = null;
    let glUniforms = {};
    let ctx2d = null;
    let startTimeMs = performance.now();

    const REDUCED_MOTION = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function esc(s) {
      return String(s ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c]));
    }

    function initAuraShader() {
      const canvas = document.getElementById("auraCanvas");
      if (!canvas) return false;
      const ctx = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: true });
      if (!ctx) {
        ctx2d = canvas.getContext("2d");
        return false;
      }

      const vsSrc = `
        attribute vec2 aPos;
        void main() { gl_Position = vec4(aPos, 0.0, 1.0); }
      `;
      const fsSrc = `
        precision mediump float;
        uniform vec2 iResolution;
        uniform float iTime;
        uniform float uSpeed;
        uniform float uScale;
        uniform float uFrequency;
        uniform float uAmplitude;
        uniform float uMix;
        uniform vec3 uColor;
        const float TAU = 6.283185;
        vec2 turb(vec2 pos, float t, float it) {
          mat2 rotation = mat2(0.6, -0.25, 0.25, 0.9);
          mat2 layerRotation = mat2(0.6, -0.8, 0.8, 0.6);
          float frequency = mix(2.0, 12.0, uFrequency);
          float amplitude = uAmplitude;
          float animTime = t * 0.14 * uSpeed;
          for (int i = 0; i < 4; i++) {
            vec2 rpos = pos * rotation;
            vec2 wave = sin(frequency * rpos + float(i) * animTime + it);
            pos += (amplitude / frequency) * rotation[0] * wave;
            rotation *= layerRotation;
            amplitude *= mix(1.0, max(wave.x, wave.y), 0.12);
            frequency *= 1.4;
          }
          return pos;
        }
        void main() {
          vec2 uv = gl_FragCoord.xy / iResolution.xy;
          vec2 pos = uv - 0.5;
          pos.x *= iResolution.x / iResolution.y;
          float t = iTime * 0.6;
          vec3 pp = vec3(0.0);
          vec3 bloom = vec3(0.0);
          vec2 prevPos = turb(pos, t, -0.05);
          for (float i = 1.0; i <= 20.0; i++) {
            float iter = i / 20.0;
            vec2 st = turb(pos, t, iter * 3.8);
            float d = abs(length(st) - uScale);
            float pd = distance(st, prevPos);
            prevPos = st;
            float dyn = exp2(pd * 2.0 * 1.4427) - 1.0;
            float ds = smoothstep(0.0, 0.015 + max(dyn, 0.002), d);
            vec3 c = mix(uColor, vec3(0.45, 0.92, 1.0), iter * 0.35);
            pp += (ds - 1.0) * c;
            bloom += clamp(1.0 / max(d + dyn, 0.004), 0.0, 120.0) * c;
          }
          pp *= 0.05;
          bloom = bloom / (bloom + 450.0);
          vec3 col = (-pp + bloom * 1.65) * 1.2;
          col = (col * 3.6) / (1.0 + col * 3.6);
          float edgeFade = 1.0 - smoothstep(0.28, 0.49, length(pos));
          float a = clamp(dot(col, vec3(0.299, 0.587, 0.114)) * uMix * edgeFade, 0.0, 1.0);
          gl_FragColor = vec4(col * uMix * edgeFade, a);
        }
      `;

      function compile(type, src) {
        const sh = ctx.createShader(type);
        ctx.shaderSource(sh, src);
        ctx.compileShader(sh);
        if (!ctx.getShaderParameter(sh, ctx.COMPILE_STATUS)) return null;
        return sh;
      }
      const vs = compile(ctx.VERTEX_SHADER, vsSrc);
      const fs = compile(ctx.FRAGMENT_SHADER, fsSrc);
      if (!vs || !fs) return false;
      const prog = ctx.createProgram();
      ctx.attachShader(prog, vs);
      ctx.attachShader(prog, fs);
      ctx.linkProgram(prog);
      if (!ctx.getProgramParameter(prog, ctx.LINK_STATUS)) return false;

      ctx.useProgram(prog);
      const buf = ctx.createBuffer();
      ctx.bindBuffer(ctx.ARRAY_BUFFER, buf);
      ctx.bufferData(ctx.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, -1,1, 1,-1, 1,1]), ctx.STATIC_DRAW);
      const loc = ctx.getAttribLocation(prog, "aPos");
      ctx.enableVertexAttribArray(loc);
      ctx.vertexAttribPointer(loc, 2, ctx.FLOAT, false, 0, 0);

      gl = ctx;
      glProg = prog;
      ["iResolution", "iTime", "uSpeed", "uScale", "uFrequency", "uAmplitude", "uMix", "uColor"].forEach(n => {
        glUniforms[n] = ctx.getUniformLocation(prog, n);
      });
      return true;
    }

    function setVizMode(mode) {
      vizMode = mode;
      const sel = document.getElementById("vizSelect");
      if (sel && sel.value !== mode) sel.value = mode;
      const aura = document.getElementById("auraCanvas");
      const bars = document.getElementById("barStage");
      if (mode === "bars") {
        aura.style.display = "none";
        bars.classList.add("show");
      } else {
        aura.style.display = "block";
        bars.classList.remove("show");
      }
    }

    function renderVisualLoop() {
      let energy = 0;
      if (analyser && analyserBins) {
        analyser.getByteFrequencyData(analyserBins);
        let sum = 0;
        for (let i = 0; i < analyserBins.length; i++) sum += analyserBins[i];
        energy = sum / Math.max(1, analyserBins.length * 255);
      } else if (callActive && !callMuted) {
        energy = 0.25 + 0.14 * Math.sin(vizPhase * 2.8);
      }

      if (vizMode === "bars") {
        const heights = [0.45, 0.72, 1.0, 0.82, 0.55];
        const els = document.querySelectorAll("#barStage .hero-bar");
        els.forEach((el, idx) => {
          const bin = analyserBins ? (analyserBins[(idx * 3) % analyserBins.length] / 255) : (callActive ? (0.35 + 0.55 * Math.abs(Math.sin(vizPhase * 2.4 + idx * 0.7))) : 0.14);
          const px = Math.round(32 + bin * 128 * heights[idx]);
          el.style.height = px + "px";
          el.style.opacity = callActive ? "1" : "0.55";
        });
      } else if (gl && glProg) {
        const c = document.getElementById("auraCanvas");
        gl.viewport(0, 0, c.width, c.height);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        const elapsed = (performance.now() - startTimeMs) / 1000;
        gl.uniform2f(glUniforms.iResolution, c.width, c.height);
        gl.uniform1f(glUniforms.iTime, REDUCED_MOTION ? 1.0 : elapsed);
        gl.uniform1f(glUniforms.uSpeed, callActive ? (1.4 + energy * 1.8) : 0.55);
        gl.uniform1f(glUniforms.uScale, vizMode === "radial" ? (0.28 + energy * 0.1) : (0.19 + energy * 0.12));
        gl.uniform1f(glUniforms.uFrequency, vizMode === "radial" ? 0.85 : (0.35 + energy * 0.45));
        gl.uniform1f(glUniforms.uAmplitude, callActive ? (0.38 + energy * 0.5) : 0.22);
        gl.uniform1f(glUniforms.uMix, callActive ? 1.15 : 0.75);
        gl.uniform3f(glUniforms.uColor, 0.12, 0.84, 0.98);
        gl.drawArrays(gl.TRIANGLES, 0, 6);
      } else if (ctx2d) {
        const c = document.getElementById("auraCanvas");
        const w = c.width, h = c.height, cx = w / 2, cy = h / 2;
        ctx2d.clearRect(0, 0, w, h);
        const r = 56 + energy * 48;
        const g = ctx2d.createRadialGradient(cx, cy, 8, cx, cy, r * 1.8);
        g.addColorStop(0, callActive ? "rgba(34,211,238,0.85)" : "rgba(34,211,238,0.45)");
        g.addColorStop(1, "rgba(4,6,10,0)");
        ctx2d.fillStyle = g;
        ctx2d.beginPath();
        ctx2d.arc(cx, cy, r * 1.8, 0, Math.PI * 2);
        ctx2d.fill();
      }

      if (!REDUCED_MOTION) {
        vizPhase += callActive ? 0.05 : 0.018;
        requestAnimationFrame(renderVisualLoop);
      }
    }

    function toggleChat(forceOpen) {
      chatOpen = typeof forceOpen === "boolean" ? forceOpen : !chatOpen;
      document.getElementById("hudCenter").classList.toggle("chat-open", chatOpen);
      const btn = document.getElementById("chatToggleBtn");
      btn.classList.toggle("active", chatOpen);
      btn.setAttribute("aria-expanded", chatOpen ? "true" : "false");
    }

    function openDrawer(kind) {
      lastDrawerTrigger = document.activeElement;
      activeDrawer = kind;
      document.getElementById("drawerBackdrop").classList.add("open");
      document.getElementById("sideDrawer").classList.add("open");
      document.getElementById("tasksDrawerPane").style.display = kind === "tasks" ? "flex" : "none";
      document.getElementById("opsDrawerPane").style.display = kind === "ops" ? "flex" : "none";
      document.getElementById("drawerTitle").textContent = kind === "tasks" ? "Background Subagent Queue" : "Operations & Governance";
      document.getElementById("drawerSub").textContent = kind === "tasks" ? "Non-blocking worker thread running bounded loop.run()" : "Outbound Queue, Jobs & Self-Ping, Memory Notes, Audit, Render";
      refreshState();
    }

    function closeDrawer() {
      activeDrawer = null;
      document.getElementById("drawerBackdrop").classList.remove("open");
      document.getElementById("sideDrawer").classList.remove("open");
      if (lastDrawerTrigger && lastDrawerTrigger.focus) {
        try { lastDrawerTrigger.focus(); } catch {}
      }
    }

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && activeDrawer) closeDrawer();
    });

    function appendMsg(who, text, meta) {
      if (!chatOpen) toggleChat(true);
      const feed = document.getElementById("chatFeed");
      const div = document.createElement("div");
      div.className = "msg " + who;
      div.innerHTML = esc(text) + (meta ? '<div class="msg-meta mono">' + meta + '</div>' : "");
      feed.appendChild(div);
      feed.scrollTop = feed.scrollHeight;
    }

    function setVoiceUi(statusText, live) {
      const chip = document.getElementById("voiceStateChip");
      const dot = document.getElementById("healthDot");
      const btn = document.getElementById("callBtn");
      const muteBtn = document.getElementById("muteBtn");
      if (chip) chip.textContent = statusText;
      if (dot) dot.classList.toggle("live", !!live);
      if (btn) {
        btn.textContent = callActive ? "End Call" : "Start Call";
        btn.className = "btn sm " + (callActive ? "end-call" : "primary");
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
          setVoiceUi("browser voice (" + voice + ")", true);
          ttsEnabled = true;
          document.getElementById("ttsBtn").textContent = "TTS: On";
          appendMsg("agent", "LiveKit keys are not configured on this host — active in Browser Voice Loop (" + esc(voice) + "). Set LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET for full-duplex WebRTC audio.", "<span>voice loop active</span>");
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
        appendMsg("agent", "Connected to LiveKit room " + d.room + " (voice: " + (d.voice || voice) + ", preset: " + (d.preset || preset) + "). Background tasks run asynchronously.", "<span>webrtc live</span>");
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
        return '<div class="row-item">' +
          '<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">' +
            '<div style="min-width:0;"><span class="mono" style="color:var(--muted);font-size:11px;">#' + t.id + '</span> <strong style="font-size:13px;">' + esc(t.title || t.goal.slice(0, 60)) + '</strong></div>' +
            '<div style="display:flex;align-items:center;gap:6px;">' +
              '<span class="st-pill ' + cls + '">' + esc(t.status) + '</span>' +
              (canCancel ? '<button type="button" class="btn sm end-call" onclick="cancelTask(' + t.id + ')">Cancel</button>' : '') +
            '</div>' +
          '</div>' +
          '<div style="font-size:11.5px;color:var(--muted);">' + esc(t.goal) + '</div>' +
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
          return '<div class="row-flex">' +
            '<div style="flex:1;min-width:220px;">' +
              '<div style="font-size:12px;margin-bottom:4px;"><span class="mono" style="color:var(--muted);">#' + d.id + '</span> <span class="st-pill st-' + (pend ? "queued" : "done") + '">' + esc(d.status) + '</span> <span style="color:var(--muted);">thread ' + esc(d.message_id) + '</span></div>' +
              '<div style="font-size:13px;">' + esc(d.text) + '</div>' +
            '</div>' +
            (pend ? '<div style="display:flex;gap:6px;"><button type="button" class="btn sm primary" onclick="approveDraft(' + d.id + ')">Approve &amp; Send</button><button type="button" class="btn sm end-call" onclick="dismissDraft(' + d.id + ')">Dismiss</button></div>' : '') +
          '</div>';
        }).join("");
      } else if (activeTab === "jobs") {
        const sp = state.self_ping || {};
        const jobs = state.jobs || [];
        body.innerHTML =
          '<div class="row-flex">' +
            '<div>' +
              '<strong>Render Self-Ping Keeper</strong> ' +
              '<span class="chip ' + (sp.enabled ? "ok" : "warn") + ' mono">' + (sp.enabled ? "ACTIVE" : "UNSET") + '</span>' +
              '<div class="mono" style="font-size:11px;color:var(--muted);margin-top:4px;">target: ' + esc(sp.target || "(none configured)") + ' &middot; interval: ' + (sp.interval_s || 600) + 's &middot; pings: ' + (sp.pings || 0) + (sp.last_status ? ' &middot; HTTP ' + sp.last_status : '') + '</div>' +
            '</div>' +
            '<button type="button" class="btn sm" onclick="triggerPing()">Ping Now</button>' +
          '</div>' +
          jobs.map(j =>
            '<div class="row-flex">' +
              '<div><strong>' + esc(j.name) + '</strong> <span style="color:var(--muted);font-size:12px;">(' + esc(j.payload) + ')</span><div class="mono" style="font-size:11px;color:var(--muted);">every ' + esc(j.every_s) + 's &middot; last: ' + esc(j.last_run || "never") + '</div></div>' +
              '<button type="button" class="btn sm" data-job="' + esc(j.name) + '" onclick="runJobNow(this.dataset.job)">Run Now</button>' +
            '</div>'
          ).join("");
      } else if (activeTab === "workspace") {
        const notes = state.notes || [];
        const files = state.files || [];
        body.innerHTML =
          '<form class="task-form" onsubmit="event.preventDefault(); addNoteSubmit();">' +
            '<label for="newNoteInput" class="sr-only">Persistent memory note</label>' +
            '<input id="newNoteInput" type="text" style="flex:1;" placeholder="Save a persistent note into izgiv memory..." />' +
            '<button type="submit" class="btn primary sm">Save Note</button>' +
          '</form>' +
          '<div class="kv"><div class="k">MEMORY NOTES (' + notes.length + ')</div>' +
            (notes.map(n => '<div style="margin-top:8px;"><span class="mono" style="font-size:11px;color:var(--muted);">' + esc(n.ts) + '</span><div class="v">' + esc(n.text) + '</div></div>').join("") || '<div class="v" style="color:var(--muted);">No memory notes saved yet. Add one above.</div>') +
          '</div>' +
          '<div class="kv"><div class="k">JAILED WORKSPACE FILES (FILE_ROOT)</div>' +
            (files.map(f => '<div class="v mono" style="margin-top:6px;">' + esc(f) + '</div>').join("") || '<div class="v" style="color:var(--muted);">No workspace files created yet.</div>') +
          '</div>';
      } else if (activeTab === "events") {
        const ev = state.events || [];
        body.innerHTML = ev.map(e =>
          '<div class="row-flex" style="padding:8px 16px;">' +
            '<div style="font-size:12px;"><span class="chip cyan mono">' + esc(e.kind) + '</span> <span style="margin-left:8px;">' + esc(e.detail) + '</span></div>' +
            '<span class="mono" style="font-size:11px;color:var(--muted);">' + esc(e.ts) + '</span>' +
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
        body.innerHTML = items.map(([k, v]) =>
          '<div class="kv"><div class="k">' + esc(k) + '</div><div class="v">' + esc(v) + '</div></div>'
        ).join("");
      }
    }

    async function refreshState() {
      try {
        const r = await fetch("./api/state");
        if (r.status === 401) { window.location.reload(); return; }
        state = await r.json();
        document.getElementById("healthDot").classList.add("ready");
        document.getElementById("uptimeChip").textContent = (state.uptime_s || 0) + "s";
        document.getElementById("modelsChip").textContent = "models: " + ((state.models || []).join(", ") || "none");
        const qc = state.task_counts || {};
        document.getElementById("queueCountBadge").textContent = (qc.queued || 0) + (qc.running || 0) ? ((qc.running || 0) + " active / " + (qc.queued || 0) + " q") : (qc.done || 0) + " done";

        const sp = state.self_ping || {};
        const spEl = document.getElementById("selfPingChip");
        spEl.textContent = sp.enabled ? ("ping: " + (sp.last_status || "armed") + " (" + (sp.pings || 0) + ")") : "ping: standby";
        spEl.className = "chip mono " + (sp.enabled && sp.last_ok !== false ? "ok" : "");

        const vc = state.render || {};
        const vEl = document.getElementById("voiceChip");
        vEl.textContent = vc.livekit_configured ? "livekit: live" : "voice: browser";
        vEl.className = "chip mono " + (vc.livekit_configured ? "ok" : "");

        document.getElementById("logoutBtn").style.display = vc.auth_enabled ? "inline-flex" : "none";
        document.getElementById("authWarnBanner").style.display = vc.auth_enabled ? "none" : "flex";

        const pendDrafts = (state.drafts || []).filter(d => d.status === "pending").length;
        document.getElementById("draftCount").textContent = pendDrafts;
        document.getElementById("opsDraftCount").textContent = pendDrafts;

        renderTasks();
        renderOps();
      } catch {}
    }

    initAuraShader();
    renderVisualLoop();
    refreshState();
    setInterval(refreshState, 3000);
  </script>
</body>
</html>"""
