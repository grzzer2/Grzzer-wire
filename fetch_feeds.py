<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Grzzer Wire — v5.0 Broadcast Control</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #07090d;
      --panel: #0e131b;
      --panel-2: #131a25;
      --line: rgba(255,255,255,.09);
      --text: #eef2f7;
      --muted: #8b96a8;
      --accent: #e11d48;
      --accent-2: #fb7185;
      --sky: #38bdf8;
      --ok: #10b981;
      --warn: #f59e0b;
      --radius: 12px;
      --max: 1400px;
    }
    * { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; background: var(--bg); color: var(--text); font-family: Inter, system-ui, -apple-system, sans-serif; }
    a { color: inherit; text-decoration: none; }
    .num { font-variant-numeric: tabular-nums; }

    .masthead { position: sticky; top: 0; z-index: 60; background: rgba(7,9,13,.92); backdrop-filter: blur(12px); border-bottom: 1px solid var(--line); }
    .masthead-in { max-width: var(--max); margin: 0 auto; padding: 0 16px; height: 56px; display: flex; align-items: center; gap: 14px; }
    .brand { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }
    .brand-badge { background: var(--accent); color: #fff; font-family: "Barlow Condensed", sans-serif; font-weight: 800; font-size: 20px; letter-spacing: .04em; padding: 4px 9px; border-radius: 6px; }
    .brand-title { font-family: "Barlow Condensed", sans-serif; font-weight: 800; font-size: 21px; letter-spacing: .04em; text-transform: uppercase; line-height: 1; }
    .brand-sub { font-size: 9.5px; color: var(--muted); letter-spacing: .12em; text-transform: uppercase; font-weight: 700; }

    .nav { display: flex; align-items: center; gap: 2px; overflow-x: auto; scrollbar-width: none; flex: 1; }
    .nav::-webkit-scrollbar { display: none; }
    .nav button { background: none; border: 0; color: var(--muted); font-family: "Barlow Condensed", sans-serif; font-weight: 700; font-size: 15px; letter-spacing: .06em; text-transform: uppercase; padding: 8px 10px; cursor: pointer; border-bottom: 2px solid transparent; white-space: nowrap; }
    .nav button:hover { color: #fff; }
    .nav button.active { color: #fff; border-bottom-color: var(--accent); }

    .mast-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
    .pill-btn { background: var(--panel); border: 1px solid var(--line); color: var(--text); border-radius: 8px; padding: 6px 10px; font-size: 11px; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
    .pill-btn:hover { border-color: rgba(255,255,255,.24); }
    .pill-btn.active { border-color: var(--accent); background: rgba(225,29,72,.16); color: #fff; }
    .kbd { font-size: 9.5px; color: var(--muted); background: rgba(255,255,255,.06); padding: 1px 5px; border-radius: 4px; }

    .ticker { background: #0b0f16; border-bottom: 1px solid var(--line); overflow: hidden; }
    .ticker-in { max-width: var(--max); margin: 0 auto; height: 34px; display: flex; align-items: center; overflow: hidden; }
    .ticker-tag { position: relative; z-index: 2; background: var(--accent); color: #fff; font-family: "Barlow Condensed", sans-serif; font-weight: 800; font-size: 12px; letter-spacing: .08em; text-transform: uppercase; padding: 0 11px; height: 100%; display: flex; align-items: center; flex-shrink: 0; box-shadow: 8px 0 14px #0b0f16; }
    .ticker-track { position: relative; z-index: 1; display: flex; align-items: center; gap: 36px; padding-left: 22px; white-space: nowrap; will-change: transform; animation: marquee 140s linear infinite; }
    .ticker-track:hover { animation-play-state: paused; }
    .ticker-item { font-size: 12px; color: #cbd5e1; display: inline-flex; align-items: center; gap: 8px; }
    .ticker-item::before { content: "•"; color: var(--accent-2); }
    @keyframes marquee { 0% { transform: translateX(0); } 100% { transform: translateX(-50%); } }

    .wrap { max-width: var(--max); margin: 0 auto; padding: 14px 16px 56px; }
    .filterbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
    .desk-tabs { display: flex; flex-wrap: wrap; gap: 6px; }
    .desk-tab { background: var(--panel); border: 1px solid var(--line); color: var(--muted); border-radius: 8px; padding: 6px 11px; font-size: 11.5px; font-weight: 700; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; }
    .desk-tab.active { background: var(--accent); border-color: var(--accent); color: #fff; }
    .desk-tab .cnt { font-size: 10px; opacity: .8; }
    .search { background: var(--panel); border: 1px solid var(--line); color: var(--text); border-radius: 8px; padding: 7px 12px; font-size: 12.5px; width: 230px; outline: none; }
    .search:focus { border-color: var(--sky); }

    .trendbar { display: flex; align-items: center; gap: 6px; overflow-x: auto; padding-bottom: 6px; margin-bottom: 12px; scrollbar-width: none; }
    .trend-lbl { font-size: 10px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); flex-shrink: 0; margin-right: 2px; }
    .trend-chip { background: rgba(255,255,255,.04); border: 1px solid var(--line); color: #cbd5e1; border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 600; cursor: pointer; white-space: nowrap; }
    .trend-chip:hover, .trend-chip.active { border-color: var(--sky); color: #fff; background: rgba(56,189,248,.14); }

    .hero-grid { display: grid; grid-template-columns: 1.55fr 1fr; gap: 14px; margin-bottom: 16px; }
    @media (max-width: 980px) { .hero-grid { grid-template-columns: 1fr; } }

    .lead { position: relative; border-radius: var(--radius); overflow: hidden; min-height: 360px; background: #0d131d; border: 1px solid var(--line); display: flex; flex-direction: column; justify-content: flex-end; }
    .lead img.bg { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; filter: brightness(.42) contrast(1.08); }
    .lead::after { content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, rgba(7,9,13,.15) 0%, rgba(7,9,13,.78) 58%, rgba(7,9,13,.97) 100%); }
    .lead-body { position: relative; z-index: 2; padding: 22px; }
    .kicker { display: inline-flex; align-items: center; gap: 7px; font-size: 10.5px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: var(--accent-2); margin-bottom: 8px; }
    .lead h1 { margin: 0 0 8px; font-family: "Barlow Condensed", sans-serif; font-weight: 800; font-size: clamp(28px, 4vw, 44px); line-height: .98; letter-spacing: .01em; text-transform: uppercase; }
    .lead p { margin: 0 0 14px; color: #cbd5e1; font-size: 13.5px; line-height: 1.5; max-width: 62ch; }
    .lead-cta { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .btn-pri { background: var(--accent); color: #fff; border: 0; border-radius: 8px; padding: 8px 14px; font-size: 12px; font-weight: 800; letter-spacing: .04em; text-transform: uppercase; cursor: pointer; }
    .btn-sec { background: rgba(14,19,27,.88); color: #fff; border: 1px solid rgba(255,255,255,.18); border-radius: 8px; padding: 8px 12px; font-size: 12px; font-weight: 700; cursor: pointer; }

    .telemetry { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 16px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px; }
    .tele-head { display: flex; flex-direction: column; gap: 8px; }
    .tele-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
    .tele-head h3 { margin: 0; font-family: "Barlow Condensed", sans-serif; font-size: 18px; letter-spacing: .06em; text-transform: uppercase; }
    .countdown { font-size: 10.5px; font-weight: 800; color: var(--warn); background: rgba(245,158,11,.14); border: 1px solid rgba(245,158,11,.35); padding: 2px 8px; border-radius: 999px; }
    .tix-tabs { display: flex; gap: 4px; flex-wrap: wrap; }
    .tix-tab { background: rgba(255,255,255,.05); border: 1px solid var(--line); color: var(--muted); border-radius: 6px; padding: 3px 7px; font-size: 10px; font-weight: 800; cursor: pointer; text-transform: uppercase; }
    .tix-tab.active { background: var(--accent); border-color: var(--accent); color: #fff; }
    .tix-tab.promo-aew:not(.active) { border-color: rgba(56,189,248,.28); color: #bae6fd; }
    .tix-tab.promo-wwe:not(.active) { border-color: rgba(251,113,133,.28); color: #fecdd3; }
    .tele-event { font-size: 12px; color: var(--muted); font-weight: 600; }
    .tele-hero { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
    .tele-big { display: flex; align-items: baseline; gap: 10px; }
    .tele-big strong { font-family: "Barlow Condensed", sans-serif; font-size: 46px; font-weight: 800; line-height: 1; }
    .tele-delta { font-size: 12px; font-weight: 800; color: #34d399; background: rgba(16,185,129,.14); padding: 3px 8px; border-radius: 6px; }
    .ring-wrap { position: relative; width: 54px; height: 54px; flex-shrink: 0; }
    .ring-label { position: inset: 0; position: absolute; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 800; }
    .chart-box { position: relative; background: #090d14; border: 1px solid var(--line); border-radius: 10px; padding: 8px; }
    .chart-tip { font-size: 10.5px; color: var(--muted); margin-bottom: 4px; display: flex; justify-content: space-between; }
    .tele-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    .tstat { background: var(--panel-2); border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; }
    .tstat strong { display: block; font-size: 15px; font-weight: 800; }
    .tstat span { font-size: 9.5px; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }

    .sec-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin: 18px 0 10px; padding-bottom: 6px; border-bottom: 1px solid var(--line); }
    .sec-head h2 { margin: 0; font-family: "Barlow Condensed", sans-serif; font-size: 20px; font-weight: 800; letter-spacing: .05em; text-transform: uppercase; display: flex; align-items: center; gap: 8px; }
    .sec-head h2::before { content: ""; width: 4px; height: 18px; background: var(--accent); border-radius: 2px; }
    .sec-link { font-size: 11px; font-weight: 800; color: var(--sky); text-transform: uppercase; letter-spacing: .06em; }

    .video-rail { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
    @media (max-width: 1100px) { .video-rail { grid-template-columns: repeat(2, 1fr); } }
    @media (max-width: 560px) { .video-rail { grid-template-columns: 1fr; } }
    .vcard { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; display: flex; flex-direction: column; }
    .vthumb { position: relative; aspect-ratio: 16/9; background: #05070b; overflow: hidden; }
    .vthumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .vplay { position: absolute; left: 8px; bottom: 8px; background: rgba(7,9,13,.88); border: 1px solid rgba(255,255,255,.22); color: #fff; font-size: 10px; font-weight: 800; padding: 3px 7px; border-radius: 5px; }
    .vbody { padding: 10px 12px; display: flex; flex-direction: column; gap: 6px; flex: 1; }
    .vmeta { font-size: 10px; font-weight: 800; color: var(--sky); text-transform: uppercase; letter-spacing: .05em; }
    .vtitle { font-size: 12.5px; font-weight: 700; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }

    .body-grid { display: grid; grid-template-columns: 1.85fr 1fr; gap: 16px; align-items: start; }
    @media (max-width: 1024px) { .body-grid { grid-template-columns: 1fr; } }
    .wire-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
    @media (max-width: 640px) { .wire-grid { grid-template-columns: 1fr; } }
    .wcard { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 13px 14px; display: flex; flex-direction: column; gap: 7px; }
    .wcard-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: .05em; color: var(--accent-2); }
    .wcard h3 { margin: 0; font-size: 14px; line-height: 1.35; font-weight: 700; }
    .wcard-foot { display: flex; justify-content: space-between; align-items: center; margin-top: auto; padding-top: 6px; border-top: 1px solid rgba(255,255,255,.05); font-size: 11px; color: var(--muted); }
    .mini-btn { background: none; border: 0; color: var(--sky); font-size: 11px; font-weight: 700; cursor: pointer; padding: 0; }

    .rail { display: flex; flex-direction: column; gap: 14px; }
    .rail-card { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 14px; }
    .rail-card h3 { margin: 0 0 10px; font-family: "Barlow Condensed", sans-serif; font-size: 17px; letter-spacing: .05em; text-transform: uppercase; }
    .x-item { padding: 9px 0; border-bottom: 1px solid rgba(255,255,255,.06); font-size: 12.5px; line-height: 1.42; }
    .x-item:last-child { border-bottom: 0; }
    .x-handle { font-size: 10.5px; font-weight: 800; color: var(--sky); }
    .status-row { display: flex; justify-content: space-between; font-size: 12px; padding: 5px 0; border-bottom: 1px solid rgba(255,255,255,.05); }
    .status-row:last-child { border-bottom: 0; }

    .spoiler-blur { filter: blur(7px); user-select: none; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.76); backdrop-filter: blur(6px); z-index: 100; display: none; align-items: center; justify-content: center; padding: 16px; }
    .modal-backdrop.open { display: flex; }
    .modal { width: min(760px, 100%); max-height: 86vh; overflow: auto; background: var(--panel); border: 1px solid rgba(255,255,255,.16); border-radius: 14px; padding: 20px; }
    .modal-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; border-bottom: 1px solid var(--line); padding-bottom: 12px; margin-bottom: 14px; }
    .modal-body p { margin: 0 0 12px; line-height: 1.65; color: #dbe4f0; font-size: 14.5px; }
    .spot { position: relative; overflow: hidden; }
    .spot::after { content: ""; position: absolute; inset: 0; pointer-events: none; background: radial-gradient(240px circle at var(--mx, 50%) var(--my, 50%), rgba(255,255,255,.055), transparent 70%); opacity: 0; transition: opacity .25s ease; }
    .spot:hover::after { opacity: 1; }
  </style>
</head>
<body>
  <header class="masthead">
    <div class="masthead-in">
      <a class="brand" href="#top" onclick="setDesk('ALL');return false;">
        <span class="brand-badge">GW</span>
        <span>
          <div class="brand-title">Grzzer Wire</div>
          <div class="brand-sub">v5.0 Broadcast Control</div>
        </span>
      </a>
      <nav class="nav" id="topNav">
        <button class="active" data-desk="ALL">Home</button>
        <button data-desk="AEW">AEW</button>
        <button data-desk="WWE">WWE</button>
        <button data-desk="Jets">NFL</button>
        <button data-desk="Marvel">Marvel</button>
        <button data-desk="Gaming">Gaming</button>
        <button data-desk="Business">Business</button>
        <button data-desk="YouTube">YouTube</button>
        <button data-view="breakdowns">Breakdowns</button>
        <button data-view="saved">Saved</button>
      </nav>
      <div class="mast-actions">
        <button class="pill-btn" id="spoilerBtn" onclick="toggleSpoiler()">Spoiler Shield</button>
        <button class="pill-btn" onclick="openJump()">Jump <span class="kbd">Ctrl+K</span></button>
        <button class="pill-btn" id="syncBtn" onclick="syncNow()">↻ Sync</button>
      </div>
    </div>
  </header>

  <div class="ticker">
    <div class="ticker-in">
      <div class="ticker-tag">Breaking</div>
      <div class="ticker-track" id="tickerTrack"></div>
    </div>
  </div>

  <main class="wrap" id="top">
    <div class="filterbar">
      <div class="desk-tabs" id="deskTabs"></div>
      <input class="search" id="search" type="search" placeholder="Search wire, gaming, GPUs, NFL, MCU…" oninput="render()" />
    </div>
    <div class="trendbar" id="trendBar"></div>
    <div id="app"></div>
  </main>

  <div class="modal-backdrop" id="readerModal" onclick="if(event.target===this)closeReader()">
    <div class="modal">
      <div class="modal-head">
        <div>
          <div class="kicker" id="readerMeta"></div>
          <h2 id="readerTitle" style="margin:0;font-family:'Barlow Condensed',sans-serif;font-size:28px;text-transform:uppercase;"></h2>
        </div>
        <button class="btn-sec" onclick="closeReader()">✕</button>
      </div>
      <div class="modal-body" id="readerBody"></div>
      <div style="display:flex;gap:10px;margin-top:14px;">
        <a class="btn-pri" id="readerOrig" href="#" target="_blank" rel="noopener">Open Original Source ↗</a>
        <button class="btn-sec" id="readerSave" onclick="toggleSaveCurrent()">Save Story</button>
      </div>
    </div>
  </div>

  <div class="modal-backdrop" id="jumpModal" onclick="if(event.target===this)closeJump()">
    <div class="modal" style="max-width:520px;">
      <div class="modal-head">
        <h2 style="margin:0;font-family:'Barlow Condensed',sans-serif;font-size:24px;text-transform:uppercase;">Command Jump</h2>
        <button class="btn-sec" onclick="closeJump()">✕</button>
      </div>
      <input class="search" id="jumpInput" style="width:100%;margin-bottom:12px;" placeholder="Type a desk, show, or creator…" oninput="renderJumpList()" />
      <div id="jumpList" style="display:flex;flex-direction:column;gap:6px;"></div>
    </div>
  </div>

  <script>
    const FEED_URL = "./feed.json";
    const FALLBACK = {
      updatedAt: new Date().toISOString(),
      trending: [
        { label: "Revolution", query: "Revolution", count: 14 },
        { label: "Gaming / HW", query: "PS5", count: 12 },
        { label: "Tickets / Gate", query: "ticket", count: 12 },
        { label: "Jets", query: "Jets", count: 9 },
        { label: "Giants", query: "Giants", count: 9 }
      ],
      ticketEvents: [
        { id: "rev2027", promo: "AEW", label: "AEW Rev", event: "AEW Revolution 2027 • SoFi Stadium", date: "2027-04-10T19:00:00-07:00", distributed: "18,021", setup: "25,358", available: "7,337", getIn: "$78.95", delta: "+378" },
        { id: "aew-dynasty-27", promo: "AEW", label: "Dynasty", event: "AEW Dynasty • M&S Bank Arena (Liverpool)", date: "2027-02-07T17:00:00Z", distributed: "—", setup: "10,297", available: "—", getIn: "—", delta: "Tracking" },
        { id: "aew-grandslam-uk-27", promo: "AEW", label: "Grand Slam", event: "AEW Grand Slam: London • The O2 Arena", date: "2027-02-10T19:00:00Z", distributed: "—", setup: "—", available: "—", getIn: "—", delta: "Tracking" },
        { id: "wwe-rumble-27", promo: "WWE", label: "Rumble", event: "WWE Royal Rumble • State Farm Stadium", date: "2027-02-06T15:30:00-07:00", distributed: "—", setup: "—", available: "—", getIn: "—", delta: "Tracking" },
        { id: "wm43", promo: "WWE", label: "WM 43", event: "WWE WrestleMania 43 • Riyadh", date: "2027-04-10T19:00:00+03:00", distributed: "—", setup: "—", available: "—", getIn: "—", delta: "Tracking" }
      ],
      ticketHistory: { rev2027: [{ t: "2026-12-28T20:00Z", v: 18021 }] },
      social: [
        { handle: "@WrestleTix", tag: "AEW", text: "AEW Revolution 2027 (SoFi Stadium) • 18,021 distributed (+378), 25,358 setup, 7,337 available, $78.95 get-in.", link: "https://x.com/WrestleTix" },
        { handle: "@AEWTicketMap", tag: "AEW", text: "Tracking Revolution 2027 seating chart adjustments and upcoming Dynasty / Grand Slam UK presale maps.", link: "https://x.com/AEWTicketMap" },
        { handle: "@grzzer1", tag: "Wire", text: "Broadcast desk monitoring AEW, WWE, Jets/Giants, Marvel, Gaming/Hardware, and wrestling business wire updates.", link: "https://x.com/grzzer1" }
      ],
      items: []
    };

    let feed = FALLBACK;
    let activeDesk = "ALL";
    let activeView = "home";
    let activeTrend = "";
    let tixPromo = "ALL";
    let tixIdx = 0;
    let spoilerShield = localStorage.getItem("gw_spoiler") === "1";
    let savedLinks = JSON.parse(localStorage.getItem("gw_saved") || "[]");
    let currentReaderItem = null;
    let lastSyncLabel = "Pending";

    const DESKS = [
      { id: "ALL", label: "All Desks" },
      { id: "AEW", label: "AEW" },
      { id: "WWE", label: "WWE" },
      { id: "Jets", label: "NY Jets" },
      { id: "Giants", label: "NY Giants" },
      { id: "Marvel", label: "Marvel" },
      { id: "Gaming", label: "Gaming & HW" },
      { id: "Business", label: "Wrestling Biz" }
    ];

    const esc = s => String(s || "").replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));
    const isSpoiler = it => /\b(result|results|winner|winners|spoiler|title change|champ|champion)\b/i.test(`${it.title || ""} ${it.summary || ""}`);
    const relTime = raw => {
      const d = new Date(raw);
      if (Number.isNaN(d.getTime())) return "";
      const m = Math.max(1, Math.round((Date.now() - d.getTime()) / 60000));
      if (m < 60) return `${m}m ago`;
      const h = Math.round(m / 60);
      return h < 36 ? `${h}h ago` : `${Math.round(h / 24)}d ago`;
    };
    const formatCountdown = raw => {
      if (!raw) return "";
      const target = new Date(raw).getTime();
      if (Number.isNaN(target)) return "";
      const diff = target - Date.now();
      if (diff <= 0) return "Live / Done";
      const d = Math.floor(diff / 86400000);
      const h = Math.floor((diff % 86400000) / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      return `${d}d ${h}h ${m}m`;
    };

    function setDesk(desk) {
      activeDesk = desk;
      activeView = "home";
      const searchEl = document.getElementById("search");
      if (searchEl) searchEl.value = "";
      syncNav();
      render();
    }
    function syncNav() {
      document.querySelectorAll("#topNav button").forEach(btn => {
        const d = btn.dataset.desk, v = btn.dataset.view;
        const isActive = (v && activeView === v) || (d && activeView === "home" && activeDesk === d);
        btn.classList.toggle("active", Boolean(isActive));
      });
      document.getElementById("spoilerBtn").classList.toggle("active", spoilerShield);
    }
    function toggleSpoiler() { spoilerShield = !spoilerShield; localStorage.setItem("gw_spoiler", spoilerShield ? "1" : "0"); syncNav(); render(); }
    function toggleSave(link) {
      if (!link) return;
      savedLinks = savedLinks.includes(link) ? savedLinks.filter(x => x !== link) : [link, ...savedLinks];
      localStorage.setItem("gw_saved", JSON.stringify(savedLinks));
      render();
    }
    function toggleSaveCurrent() { if (currentReaderItem) { toggleSave(currentReaderItem.link); updateReaderSaveBtn(); } }
    function updateReaderSaveBtn() {
      if (!currentReaderItem) return;
      document.getElementById("readerSave").textContent = savedLinks.includes(currentReaderItem.link) ? "Saved ✓" : "Save Story";
    }
    function openReaderByLink(link) {
      const it = (feed.items || []).find(x => x.link === link);
      if (!it) return;
      currentReaderItem = it;
      document.getElementById("readerMeta").textContent = `${it.category || "Wire"} • ${it.source || ""}`;
      document.getElementById("readerTitle").textContent = it.title || "";
      const paras = Array.isArray(it.content) && it.content.length ? it.content : [it.summary || "Open the original source to read the full report."];
      document.getElementById("readerBody").innerHTML = paras.map(p => `<p>${esc(p)}</p>`).join("");
      document.getElementById("readerOrig").href = it.link || "#";
      updateReaderSaveBtn();
      document.getElementById("readerModal").classList.add("open");
    }
    function closeReader() { document.getElementById("readerModal").classList.remove("open"); }
    function openJump() { document.getElementById("jumpModal").classList.add("open"); const i = document.getElementById("jumpInput"); i.value = ""; renderJumpList(); setTimeout(() => i.focus(), 20); }
    function closeJump() { document.getElementById("jumpModal").classList.remove("open"); }
    function renderJumpList() {
      const q = (document.getElementById("jumpInput").value || "").toLowerCase().trim();
      const entries = [
        ...DESKS.map(d => ({ label: `Desk: ${d.label}`, fn: () => setDesk(d.id) })),
        { label: "View: Video Breakdowns", fn: () => { activeView = "breakdowns"; syncNav(); render(); } },
        { label: "View: Saved Stories", fn: () => { activeView = "saved"; syncNav(); render(); } },
        { label: "Action: Force Sync Feed", fn: () => syncNow() }
      ].filter(e => !q || e.label.toLowerCase().includes(q));
      document.getElementById("jumpList").innerHTML = entries.map((e, idx) => `<button class="btn-sec" style="text-align:left;" onclick="jumpExec(${idx})">${esc(e.label)}</button>`).join("");
      window._jumpEntries = entries;
    }
    function jumpExec(idx) { const e = (window._jumpEntries || [])[idx]; closeJump(); if (e) e.fn(); }

    function interactiveChartHtml(hist, id) {
      const pts = Array.isArray(hist) ? hist.filter(p => p && typeof p.v === "number") : [];
      if (pts.length < 2) return `<div class="chart-tip"><span>Logging 1h snapshots… (${pts.length} pt)</span></div><svg viewBox="0 0 300 54" width="100%" height="54"></svg>`;
      const vals = pts.map(p => p.v);
      const min = Math.min(...vals), max = Math.max(...vals), span = Math.max(1, max - min);
      const coords = pts.map((p, i) => {
        const x = (i / (pts.length - 1)) * 292 + 4;
        const y = 48 - ((p.v - min) / span) * 40;
        return [x, y, p];
      });
      const poly = coords.map(c => `${c[0].toFixed(1)},${c[1].toFixed(1)}`).join(" ");
      const area = `4,52 ${poly} 296,52`;
      const last = pts[pts.length - 1];
      return `
        <div class="chart-tip" id="tip-${id}"><span>Hover velocity curve</span><span class="num">${last.v.toLocaleString()} • ${esc(last.t || "")}</span></div>
        <svg viewBox="0 0 300 54" width="100%" height="54" onmouseleave="resetChartTip('${id}',${last.v},'${esc(last.t || "")}')">
          <defs><linearGradient id="g-${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#e11d48" stop-opacity=".42"/><stop offset="100%" stop-color="#e11d48" stop-opacity="0"/></linearGradient></defs>
          <polygon points="${area}" fill="url(#g-${id})"/>
          <polyline points="${poly}" fill="none" stroke="#fb7185" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
          ${coords.map(c => `<circle cx="${c[0].toFixed(1)}" cy="${c[1].toFixed(1)}" r="3.5" fill="#fff" opacity="0" onmouseenter="setChartTip('${id}',${c[2].v},'${esc(c[2].t || "")}',this)"></circle>`).join("")}
        </svg>`;
    }
    function setChartTip(id, v, t, el) {
      const tip = document.getElementById(`tip-${id}`);
      if (tip) tip.innerHTML = `<span>Snapshot</span><span class="num">${Number(v).toLocaleString()} • ${t}</span>`;
      if (el) el.setAttribute("opacity", "1");
    }
    function resetChartTip(id, v, t) {
      const tip = document.getElementById(`tip-${id}`);
      if (tip) tip.innerHTML = `<span>Hover velocity curve</span><span class="num">${Number(v).toLocaleString()} • ${t}</span>`;
    }

    function renderTelemetry() {
      const all = (Array.isArray(feed.ticketEvents) && feed.ticketEvents.length) ? feed.ticketEvents : FALLBACK.ticketEvents;
      const events = tixPromo === "ALL" ? all : all.filter(e => String(e.promo || "").toUpperCase() === tixPromo);
      const list = events.length ? events : all;
      const revPos = list.findIndex(e => e && e.id === "rev2027");
      if (tixIdx === 0 && revPos > 0) tixIdx = revPos;
      if (tixIdx >= list.length) tixIdx = 0;
      const t = list[tixIdx] || FALLBACK.ticketEvents[0];
      const dist = parseInt(String(t.distributed || "").replace(/,/g, ""), 10);
      const setup = parseInt(String(t.setup || "").replace(/,/g, ""), 10);
      const pct = (Number.isFinite(dist) && Number.isFinite(setup) && setup > 0) ? Math.min(100, (dist / setup) * 100) : null;
      const dash = pct !== null ? (pct / 100) * 138.2 : 0;
      const hist = (feed.ticketHistory && feed.ticketHistory[t.id]) || [];
      const cd = formatCountdown(t.date);

      const hasCount = e => /^\d/.test(String(e.distributed || "").replace(/,/g, ""));
      const renderTab = e => {
        const i = list.indexOf(e);
        const promoCls = String(e.promo || "").toLowerCase() === "wwe" ? "promo-wwe" : "promo-aew";
        return `<button class="tix-tab ${promoCls} ${i === tixIdx ? "active" : ""}" onclick="tixIdx=${i};render()">${esc(e.label)}</button>`;
      };
      const liveList = list.filter(hasCount);
      const watchList = list.filter(e => !hasCount(e));
      const statusBadge = t.status || (hasCount(t) ? "Live Gate" : "TBA");

      return `
        <aside class="telemetry spot">
          <div>
            <div class="tele-head">
              <div class="tele-top">
                <h3>Gate &amp; Velocity</h3>
                <div style="display:flex;align-items:center;gap:6px;">
                  ${cd ? `<span class="countdown num">${esc(cd)}</span>` : ""}
                  <div style="display:flex;gap:4px;">
                    ${["ALL","AEW","WWE"].map(p => `<button class="tix-tab ${tixPromo === p ? "active" : ""}" onclick="tixPromo='${p}';tixIdx=0;render()">${p}</button>`).join("")}
                  </div>
                </div>
              </div>
              ${liveList.length ? `<div style="font-size:9px;font-weight:800;letter-spacing:.08em;color:#34d399;text-transform:uppercase;">Live Gate</div><div class="tix-tabs">${liveList.map(renderTab).join("")}</div>` : ""}
              ${watchList.length ? `<div style="font-size:9px;font-weight:800;letter-spacing:.08em;color:var(--muted);text-transform:uppercase;margin-top:4px;">Watchlist</div><div class="tix-tabs">${watchList.map(renderTab).join("")}</div>` : ""}
            </div>
            <div class="tele-event">${esc(t.event)} <span style="font-size:9.5px;color:var(--sky);font-weight:800;text-transform:uppercase;margin-left:6px;">${esc(statusBadge)}</span></div>
            <div class="tele-hero">
              <div class="tele-big">
                <strong id="odoCount" class="num" data-target="${esc(t.distributed)}">${esc(t.distributed)}</strong>
                <span class="tele-delta num">${esc(t.delta)}</span>
              </div>
              ${pct !== null ? `
                <div class="ring-wrap" title="${pct.toFixed(1)}% sold of ${esc(t.setup)}">
                  <svg viewBox="0 0 54 54" width="54" height="54">
                    <circle cx="27" cy="27" r="22" fill="none" stroke="rgba(255,255,255,.1)" stroke-width="4.5"/>
                    <circle cx="27" cy="27" r="22" fill="none" stroke="var(--accent)" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="${dash.toFixed(1)} 138.2" transform="rotate(-90 27 27)"/>
                  </svg>
                  <div class="ring-label num">${Math.round(pct)}%</div>
                </div>` : ""}
            </div>
            <div class="chart-box">${interactiveChartHtml(hist, t.id)}</div>
          </div>
          <div class="tele-stats num">
            <div class="tstat"><strong>${esc(t.available)}</strong><span>Available</span></div>
            <div class="tstat"><strong>${esc(t.getIn)}</strong><span>Get-In</span></div>
            <div class="tstat"><strong>${Array.isArray(hist) ? hist.length : 0}</strong><span>1h Pts</span></div>
          </div>
        </aside>`;
    }

    function videoCardHtml(v) {
      const blur = spoilerShield && isSpoiler(v) ? "spoiler-blur" : "";
      const thumb = v.image || "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg";
      return `
        <a class="vcard spot" href="${esc(v.link)}" target="_blank" rel="noopener">
          <div class="vthumb">
            <img class="${blur}" src="${esc(thumb)}" alt="" loading="lazy" />
            <span class="vplay">▶ WATCH</span>
          </div>
          <div class="vbody">
            <div class="vmeta">${esc(v.source || "YouTube")}</div>
            <div class="vtitle ${blur}">${esc(v.title)}</div>
          </div>
        </a>`;
    }

    function render() {
      const items = Array.isArray(feed.items) ? feed.items : [];
      const counts = feed.countsByCategory || {};
      const totalArticles = items.filter(x => x.type === "article").length;

      document.getElementById("deskTabs").innerHTML = DESKS.map(d => {
        const c = d.id === "ALL" ? totalArticles : (counts[d.id] || 0);
        return `<button class="desk-tab ${activeDesk === d.id && activeView === "home" ? "active" : ""}" onclick="setDesk('${d.id}')">${esc(d.label)} <span class="cnt num">${c}</span></button>`;
      }).join("");

      const trends = Array.isArray(feed.trending) ? feed.trending : [];
      document.getElementById("trendBar").innerHTML = trends.length
        ? `<span class="trend-lbl">Trending now:</span>` + trends.map(tr => `<button class="trend-chip ${activeTrend === tr.query ? "active" : ""}" onclick="activeTrend = activeTrend === '${esc(tr.query)}' ? '' : '${esc(tr.query)}';render()">${esc(tr.label)} <span class="num">${tr.count}</span></button>`).join("")
        : "";

      const tickerList = (feed.ticker && feed.ticker.length ? feed.ticker : items.filter(x => x.type === "article").slice(0, 12));
      const tickerHtml = tickerList.map(t => `<a class="ticker-item" href="${esc(t.link)}" target="_blank" rel="noopener">${esc(t.title)}</a>`).join("");
      document.getElementById("tickerTrack").innerHTML = tickerHtml + tickerHtml;

      const q = (document.getElementById("search").value || "").toLowerCase().trim();
      const matchFilter = it => {
        if (activeDesk !== "ALL" && activeDesk !== "YouTube" && it.category !== activeDesk) return false;
        if (activeTrend && !`${it.title} ${it.summary}`.toLowerCase().includes(activeTrend.toLowerCase())) return false;
        if (q && !`${it.title} ${it.summary} ${it.source}`.toLowerCase().includes(q)) return false;
        return true;
      };

      const articles = items.filter(x => x.type === "article" && matchFilter(x));
      const videos = items.filter(x => x.type === "video" && matchFilter(x));
      const app = document.getElementById("app");

      if (activeView === "saved") {
        const saved = items.filter(x => savedLinks.includes(x.link));
        app.innerHTML = `<div class="sec-head"><h2>Saved Stories (${saved.length})</h2></div><div class="wire-grid">${saved.map(wireCardHtml).join("") || "<p style='color:var(--muted)'>No saved stories yet.</p>"}</div>`;
        return;
      }
      if (activeView === "breakdowns") {
        app.innerHTML = `<div class="sec-head"><h2>Video Breakdowns (${videos.length})</h2></div><div class="video-rail">${videos.slice(0, 24).map(videoCardHtml).join("")}</div>`;
        return;
      }

      const lead = articles[0] || items[0];
      const leadBlur = spoilerShield && lead && isSpoiler(lead) ? "spoiler-blur" : "";
      const leadHtml = lead ? `
        <article class="lead spot">
          ${lead.image ? `<img class="bg ${leadBlur}" src="${esc(lead.image)}" alt="" />` : ""}
          <div class="lead-body">
            <div class="kicker">${esc(lead.category || "Wire")} • ${esc(lead.source || "")}</div>
            <h1 class="${leadBlur}">${esc(lead.title)}</h1>
            <p class="${leadBlur}">${esc(lead.summary || "")}</p>
            <div class="lead-cta">
              <button class="btn-pri" onclick="openReaderByLink('${esc(lead.link)}')">Read Lead Story →</button>
              <button class="btn-sec" onclick="toggleSave('${esc(lead.link)}')">${savedLinks.includes(lead.link) ? "Saved ✓" : "★ Save"}</button>
            </div>
          </div>
        </article>` : "";

      const railVideos = (activeDesk === "YouTube" ? videos : videos.slice(0, 4));
      const gridArticles = articles.slice(1, 25);
      const social = Array.isArray(feed.social) ? feed.social : [];

      app.innerHTML = `
        <section class="hero-grid">${leadHtml}${renderTelemetry()}</section>
        <div class="sec-head"><h2>Broadcast Video Feed</h2><a class="sec-link" href="#breakdowns" onclick="activeView='breakdowns';syncNav();render();return false;">Full Video Hub →</a></div>
        <section class="video-rail">${railVideos.map(videoCardHtml).join("")}</section>
        <div class="sec-head"><h2>Latest Wire</h2><span style="font-size:11px;color:var(--muted);" class="num">${articles.length} stories</span></div>
        <section class="body-grid">
          <div class="wire-grid">${gridArticles.map(wireCardHtml).join("")}</div>
          <aside class="rail">
            <div class="rail-card">
              <h3>X Timeline • @grzzer1</h3>
              ${social.slice(0, 6).map(s => `<div class="x-item"><div class="x-handle">${esc(s.handle || "@grzzer1")}</div><div>${esc(s.text || "")}</div></div>`).join("") || `<div class="x-item" style="color:var(--muted)">No social bridge items yet.</div>`}
            </div>
            <div class="rail-card">
              <h3>Feed Status</h3>
              <div class="status-row"><span>Total Items</span><strong class="num">${items.length}</strong></div>
              <div class="status-row"><span>Articles Shown</span><strong class="num">${articles.length}</strong></div>
              <div class="status-row"><span>Videos Matched</span><strong class="num">${videos.length}</strong></div>
              <div class="status-row"><span>Last Sync</span><strong class="num">${esc(lastSyncLabel)}</strong></div>
            </div>
          </aside>
        </section>`;
      bindSpotlights();
    }

    function wireCardHtml(it) {
      const blur = spoilerShield && isSpoiler(it) ? "spoiler-blur" : "";
      const saved = savedLinks.includes(it.link);
      return `
        <article class="wcard spot">
          <div class="wcard-top"><span>${esc(it.category || "Wire")} • ${esc(it.source || "")}</span><span class="num">${esc(relTime(it.pubDate))}</span></div>
          <h3 class="${blur}"><a href="${esc(it.link)}" target="_blank" rel="noopener" onclick="openReaderByLink('${esc(it.link)}');return false;">${esc(it.title)}</a></h3>
          <div class="wcard-foot">
            <button class="mini-btn" onclick="toggleSave('${esc(it.link)}')">${saved ? "★ Saved" : "☆ Save"}</button>
            <button class="mini-btn" onclick="openReaderByLink('${esc(it.link)}')">Read →</button>
          </div>
        </article>`;
    }

    function bindSpotlights() {
      document.querySelectorAll(".spot").forEach(el => {
        el.onmousemove = e => {
          const r = el.getBoundingClientRect();
          el.style.setProperty("--mx", `${e.clientX - r.left}px`);
          el.style.setProperty("--my", `${e.clientY - r.top}px`);
        };
      });
    }

    async function syncNow() {
      const btn = document.getElementById("syncBtn");
      btn.textContent = "↻ Syncing…";
      try {
        const res = await fetch(`${FEED_URL}?t=${Date.now()}`, { cache: "no-store" });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        feed = await res.json();
        lastSyncLabel = new Date(feed.updatedAt || Date.now()).toLocaleTimeString();
      } catch (err) {
        console.warn("Feed sync fallback:", err);
        lastSyncLabel = "Fallback";
      }
      btn.textContent = "↻ Sync";
      render();
    }

    document.querySelectorAll("#topNav button").forEach(btn => {
      btn.addEventListener("click", () => {
        if (btn.dataset.desk) setDesk(btn.dataset.desk);
        if (btn.dataset.view) { activeView = btn.dataset.view; syncNav(); render(); }
      });
    });
    window.addEventListener("keydown", e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openJump(); }
      if (e.key === "Escape") { closeReader(); closeJump(); }
    });

    const searchEl = document.getElementById("search");
    if (searchEl) searchEl.value = "";
    syncNav();
    render();
    syncNow();
  </script>
</body>
</html>
