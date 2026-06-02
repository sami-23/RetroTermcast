import os
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, 'templates'),
            static_folder=os.path.join(BASE_DIR, 'static'))

DB_PATH = os.path.join(BASE_DIR, "retrotermcast.db")

TAG_COLORS = {
    "SYSOP": "CYAN", "TECH": "GREEN", "WAREZ": "MAGENTA",
    "CRYPTO": "AMBER", "ART": "CYAN", "CHAT": "WHITE",
    "PHREAK": "GREEN", "MISC": "WHITE"
}

SEED_TAGS = list(TAG_COLORS.keys())

SEED_TRANSMISSIONS = [
    {"author": "SysopZero", "body": "Welcome to RetroTermcast BBS. Keep transmissions clean. No flooding. Enjoy the board!", "tag": "SYSOP", "color": "CYAN", "created_at": "1993-04-01T00:00:01"},
    {"author": "PhreakMaster99", "body": "Anyone got the new 2400 baud drivers working on a 386? Mine keeps dropping at 1200.", "tag": "TECH", "color": "GREEN", "created_at": "1993-04-01T01:14:22"},
    {"author": "NeonGlitch", "body": "Just cracked the new SimCity expansion. Dropping in WAREZ channel tonight at 0300.", "tag": "WAREZ", "color": "MAGENTA", "created_at": "1993-04-01T02:03:55"},
    {"author": "CryptoKat", "body": "PGP 2.3 is out. Encrypt everything. The feds are watching closer than ever.", "tag": "CRYPTO", "color": "AMBER", "created_at": "1993-04-01T03:30:10"},
    {"author": "PixelDemon", "body": "New ANSI art pack uploaded to the art section. Check out my Terminator piece, 80-col.", "tag": "ART", "color": "CYAN", "created_at": "1993-04-01T04:11:05"},
    {"author": "Warlock_X", "body": "Anyone else getting busy signal on DataNet? Been trying to connect for three hours.", "tag": "CHAT", "color": "WHITE", "created_at": "1993-04-01T05:45:30"},
    {"author": "GhostLine", "body": "Blue boxing is dead but red boxing still works on the new payphones downtown. Be careful.", "tag": "PHREAK", "color": "GREEN", "created_at": "1993-04-02T01:22:11"},
    {"author": "ModemQueen", "body": "Upgraded to a USR Courier HST 16.8k! Connection speeds are insane. Worth every penny.", "tag": "TECH", "color": "AMBER", "created_at": "1993-04-02T03:14:00"},
    {"author": "ZeroCool", "body": "Hack the planet! Anyone going to DefCon this year? Looking for a ride from Phoenix.", "tag": "CHAT", "color": "MAGENTA", "created_at": "1993-04-02T05:01:45"},
    {"author": "AsciiArtist", "body": "Spent 6 hours on a dragon piece. 132 columns wide. Available in the art channel now.", "tag": "ART", "color": "CYAN", "created_at": "1993-04-03T00:30:22"},
    {"author": "DataPhantom", "body": "Reminder: backup your floppies. Lost 40MB of source code to a bad sector last night.", "tag": "MISC", "color": "WHITE", "created_at": "1993-04-03T02:55:18"},
    {"author": "SysopZero", "body": "Board upgraded to 4 nodes. More lines coming next month. Keep the transmissions flowing!", "tag": "SYSOP", "color": "CYAN", "created_at": "1993-04-03T04:42:00"},
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    fresh = not os.path.exists(DB_PATH)
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS transmissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        author TEXT NOT NULL, body TEXT NOT NULL,
        tag TEXT NOT NULL, color TEXT NOT NULL,
        created_at TEXT NOT NULL, status TEXT DEFAULT 'LIVE'
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS tags (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL, color TEXT NOT NULL
    )""")
    if fresh:
        for tname in SEED_TAGS:
            c.execute("INSERT OR IGNORE INTO tags (name, color) VALUES (?, ?)", (tname, TAG_COLORS[tname]))
        for t in SEED_TRANSMISSIONS:
            c.execute("INSERT INTO transmissions (author, body, tag, color, created_at, status) VALUES (?,?,?,?,?,?)",
                      (t["author"], t["body"], t["tag"], t["color"], t["created_at"], "LIVE"))
    conn.commit()
    conn.close()


def row_to_dict(r):
    return {k: r[k] for k in r.keys()}


@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


@app.route("/api/transmissions", methods=["GET"])
def list_transmissions():
    tag = request.args.get("tag")
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 20))
    offset = (page - 1) * limit
    conn = get_db()
    c = conn.cursor()
    if tag and tag != "ALL":
        c.execute("SELECT COUNT(*) FROM transmissions WHERE tag=?", (tag,))
        total = c.fetchone()[0]
        c.execute("SELECT * FROM transmissions WHERE tag=? ORDER BY id DESC LIMIT ? OFFSET ?", (tag, limit, offset))
    else:
        c.execute("SELECT COUNT(*) FROM transmissions")
        total = c.fetchone()[0]
        c.execute("SELECT * FROM transmissions ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset))
    rows = [row_to_dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify({"transmissions": rows, "total": total, "page": page, "has_more": offset + len(rows) < total})


@app.route("/api/transmissions", methods=["POST"])
def create_transmission():
    data = request.get_json(force=True) or {}
    author = (data.get("author") or "").strip()[:16]
    body = (data.get("body") or "").strip()[:140]
    tag = (data.get("tag") or "MISC").upper()
    color = (data.get("color") or "GREEN").upper()
    if not author or not body:
        return jsonify({"error": "author and body required"}), 400
    if color not in ["GREEN", "AMBER", "CYAN", "WHITE", "MAGENTA"]:
        color = "GREEN"
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT name FROM tags WHERE name=?", (tag,))
    if not c.fetchone():
        tag = "MISC"
    created_at = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S")
    c.execute("INSERT INTO transmissions (author, body, tag, color, created_at, status) VALUES (?,?,?,?,?,?)",
              (author, body, tag, color, created_at, "LIVE"))
    tid = c.lastrowid
    conn.commit()
    c.execute("SELECT * FROM transmissions WHERE id=?", (tid,))
    row = row_to_dict(c.fetchone())
    conn.close()
    return jsonify({"transmission": row})


@app.route("/api/transmissions/<int:tid>", methods=["GET"])
def get_transmission(tid):
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM transmissions WHERE id=?", (tid,))
    r = c.fetchone()
    conn.close()
    if not r:
        return jsonify({"error": "not found"}), 404
    return jsonify({"transmission": row_to_dict(r)})


@app.route("/api/transmissions/<int:tid>", methods=["DELETE"])
def delete_transmission(tid):
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id FROM transmissions WHERE id=?", (tid,))
    if not c.fetchone():
        conn.close()
        return jsonify({"error": "not found"}), 404
    c.execute("DELETE FROM transmissions WHERE id=?", (tid,))
    conn.commit()
    conn.close()
    return jsonify({"deleted": True, "id": tid})


@app.route("/api/tags", methods=["GET"])
def list_tags():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT t.name, t.color, COUNT(tr.id) as count FROM tags t LEFT JOIN transmissions tr ON tr.tag=t.name GROUP BY t.name, t.color ORDER BY t.name")
    tags = [{"name": r["name"], "color": r["color"], "count": r["count"]} for r in c.fetchall()]
    conn.close()
    return jsonify({"tags": tags})


@app.route("/api/feed/latest", methods=["GET"])
def feed_latest():
    since = request.args.get("since", "")
    conn = get_db()
    c = conn.cursor()
    if since:
        c.execute("SELECT * FROM transmissions WHERE created_at > ? ORDER BY id DESC", (since,))
    else:
        c.execute("SELECT * FROM transmissions ORDER BY id DESC LIMIT 20")
    rows = [row_to_dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify({"transmissions": rows, "server_time": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S")})


@app.route("/api/stats", methods=["GET"])
def stats():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM transmissions")
    total = c.fetchone()[0]
    c.execute("SELECT COUNT(DISTINCT tag) FROM transmissions")
    active = c.fetchone()[0]
    c.execute("SELECT author FROM transmissions ORDER BY id DESC LIMIT 1")
    r = c.fetchone()
    newest = r["author"] if r else "—"
    conn.close()
    return jsonify({
        "total_transmissions": total,
        "active_tags": active,
        "newest_author": newest,
        "board_uptime_msg": "ONLINE SINCE 1993-01-01"
    })


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en" data-bs-theme="dark">
<head>
<meta charset="UTF-8">
<title>RetroTermcast BBS</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=VT323&family=Share+Tech+Mono&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #0a0e0a;
  --surface: #0f1a0f;
  --surface-2: #14241a;
  --accent: #00ff66;
  --amber: #ffb000;
  --cyan: #00e5ff;
  --magenta: #ff44cc;
  --white: #e8f8e8;
  --text: #b8ffb8;
  --muted: #4a8a4a;
  --border: #1f4f2a;
  --danger: #ff3344;
}
* { box-sizing: border-box; }
html, body {
  background: var(--bg);
  color: var(--text);
  font-family: 'Share Tech Mono', 'Courier New', monospace;
  margin: 0; padding: 0; min-height: 100vh;
}
body::before {
  content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 9999;
  background: repeating-linear-gradient(0deg, rgba(0,255,102,0.04) 0, rgba(0,255,102,0.04) 1px, transparent 1px, transparent 3px);
}
body::after {
  content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 9998;
  background: radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,0.6) 100%);
}
.bbs-header {
  position: sticky; top: 0; z-index: 100;
  background: linear-gradient(180deg, #0a1a0a, #0f1a0f);
  border-bottom: 2px solid var(--accent);
  padding: 8px 16px;
  box-shadow: 0 0 20px rgba(0,255,102,0.3);
}
.ascii-logo {
  font-family: 'VT323', monospace;
  font-size: 14px; line-height: 1.1;
  color: var(--accent); white-space: pre;
  text-shadow: 0 0 8px rgba(0,255,102,0.6);
  margin: 0;
}
.header-row {
  display: flex; justify-content: space-between; align-items: center;
  flex-wrap: wrap; gap: 12px; margin-top: 6px;
}
.board-name { font-size: 18px; color: var(--accent); font-weight: bold; letter-spacing: 2px; }
.live-indicator {
  color: var(--danger); font-weight: bold;
  animation: blink 1s steps(2) infinite;
  text-shadow: 0 0 8px var(--danger);
}
@keyframes blink { 50% { opacity: 0.2; } }
.clock { color: var(--amber); font-size: 16px; text-shadow: 0 0 4px var(--amber); }
.nav-tags { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 6px; }
.tag-pill {
  font-size: 11px; padding: 2px 8px; border: 1px solid var(--border);
  background: var(--surface-2); color: var(--text); cursor: pointer;
  transition: all 0.15s ease; border-radius: 2px;
}
.tag-pill:hover { background: var(--accent); color: var(--bg); border-color: var(--accent); }
.tag-pill.active { background: var(--accent); color: var(--bg); border-color: var(--accent); }

.main-layout {
  display: grid;
  grid-template-columns: 240px 1fr 380px;
  gap: 12px; padding: 12px;
  max-width: 1600px; margin: 0 auto;
}
@media (max-width: 1100px) { .main-layout { grid-template-columns: 1fr; } }

.panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 12px;
}
.panel-title {
  color: var(--amber); font-size: 13px; letter-spacing: 2px;
  border-bottom: 1px dashed var(--border); padding-bottom: 6px; margin-bottom: 10px;
  text-shadow: 0 0 4px var(--amber);
}
.channel-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 4px 6px; cursor: pointer; font-size: 13px;
  transition: all 0.15s ease;
}
.channel-row:hover { background: var(--surface-2); color: var(--accent); }
.channel-row.active { background: var(--accent); color: var(--bg); }
.channel-row.active::before { content: '> '; font-weight: bold; }
.channel-row .cursor { width: 12px; display: inline-block; }
.channel-row .count {
  font-size: 11px; background: var(--surface-2); padding: 1px 6px;
  border-radius: 2px; color: var(--muted);
}
.channel-row.active .count { background: var(--bg); color: var(--accent); }
.color-swatch { display: inline-block; width: 8px; height: 8px; margin-right: 4px; }

.transmission-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  padding: 10px 12px; margin-bottom: 10px;
  font-size: 13px; position: relative;
  border-radius: 2px;
  transition: all 0.2s ease;
}
.transmission-card:hover { transform: translateY(-1px); border-color: var(--accent); box-shadow: 0 2px 8px rgba(0,255,102,0.2); }
.tx-header {
  display: flex; justify-content: space-between; align-items: center;
  font-size: 11px; margin-bottom: 6px;
}
.tx-author { font-weight: bold; font-size: 14px; }
.tx-author.GREEN { color: var(--accent); }
.tx-author.AMBER { color: var(--amber); }
.tx-author.CYAN { color: var(--cyan); }
.tx-author.WHITE { color: var(--white); }
.tx-author.MAGENTA { color: var(--magenta); }
.tx-meta { color: var(--muted); font-size: 11px; }
.tx-body { color: var(--text); line-height: 1.5; word-wrap: break-word; }
.tx-divider {
  margin-top: 8px; color: var(--border); font-size: 10px;
  letter-spacing: -1px; overflow: hidden; white-space: nowrap;
}
.tx-tag-badge {
  display: inline-block; padding: 1px 6px; font-size: 10px;
  border: 1px solid var(--border); background: var(--bg);
  cursor: pointer; margin-right: 6px;
}
.tx-tag-badge:hover { border-color: var(--accent); color: var(--accent); }
.tx-delete {
  background: none; border: none; color: var(--danger);
  cursor: pointer; font-size: 14px; padding: 0 4px;
}
.tx-delete:hover { text-shadow: 0 0 6px var(--danger); }
.new-badge {
  display: inline-block; background: var(--danger); color: #fff;
  font-size: 10px; padding: 1px 4px; margin-left: 6px;
  animation: blink 0.7s steps(2) infinite;
}

.composer-field { margin-bottom: 10px; }
.composer-field label {
  display: block; font-size: 11px; color: var(--amber);
  margin-bottom: 4px; letter-spacing: 1px;
}
.composer-field input, .composer-field select, .composer-field textarea {
  width: 100%; background: var(--bg); color: var(--accent);
  border: 1px solid var(--border); padding: 6px 8px;
  font-family: inherit; font-size: 13px; border-radius: 2px;
  transition: border-color 0.15s ease;
}
.composer-field input:focus, .composer-field select:focus, .composer-field textarea:focus {
  outline: none; border-color: var(--accent); box-shadow: 0 0 6px rgba(0,255,102,0.4);
}
.composer-field textarea { resize: vertical; min-height: 70px; }
.color-radios { display: flex; flex-wrap: wrap; gap: 6px; }
.color-radio {
  cursor: pointer; padding: 4px 10px; border: 1px solid var(--border);
  font-size: 11px; background: var(--bg); transition: all 0.15s;
}
.color-radio.selected { border-width: 2px; padding: 3px 9px; }
.color-radio.GREEN { color: var(--accent); }
.color-radio.GREEN.selected { background: var(--accent); color: var(--bg); }
.color-radio.AMBER { color: var(--amber); }
.color-radio.AMBER.selected { background: var(--amber); color: var(--bg); }
.color-radio.CYAN { color: var(--cyan); }
.color-radio.CYAN.selected { background: var(--cyan); color: var(--bg); }
.color-radio.WHITE { color: var(--white); }
.color-radio.WHITE.selected { background: var(--white); color: var(--bg); }
.color-radio.MAGENTA { color: var(--magenta); }
.color-radio.MAGENTA.selected { background: var(--magenta); color: var(--bg); }
.char-counter { font-size: 11px; color: var(--muted); text-align: right; }
.char-counter.warn { color: var(--amber); }
.char-counter.danger { color: var(--danger); }
.broadcast-btn {
  width: 100%; background: var(--accent); color: var(--bg);
  border: none; padding: 10px; font-family: inherit; font-weight: bold;
  font-size: 14px; letter-spacing: 2px; cursor: pointer;
  border-radius: 2px; transition: all 0.2s ease;
}
.broadcast-btn:hover { background: #00ff88; box-shadow: 0 0 12px var(--accent); transform: translateY(-1px); }
.flash-msg {
  background: var(--accent); color: var(--bg); padding: 6px;
  text-align: center; font-weight: bold; margin-bottom: 10px;
  animation: blink 0.5s steps(2) 4;
}
.ascii-preview {
  background: var(--bg); border: 1px solid var(--border);
  padding: 8px; font-family: 'VT323', 'Courier New', monospace;
  font-size: 14px; color: var(--accent); white-space: pre;
  line-height: 1.2; overflow-x: auto; border-radius: 2px;
}

.status-footer {
  position: sticky; bottom: 0; z-index: 100;
  background: var(--surface); border-top: 1px solid var(--accent);
  padding: 6px 16px; font-size: 12px;
  display: flex; gap: 16px; flex-wrap: wrap; justify-content: space-between;
  color: var(--muted);
}
.status-footer span b { color: var(--accent); }

.feed-container { max-height: 75vh; overflow-y: auto; padding-right: 6px; }
.feed-container::-webkit-scrollbar { width: 8px; }
.feed-container::-webkit-scrollbar-track { background: var(--bg); }
.feed-container::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }
.feed-container::-webkit-scrollbar-thumb:hover { background: var(--accent); }
</style>
</head>
<body>

<header class="bbs-header">
<pre class="ascii-logo">+==================================================================+
|   *** ***  ***  RETROTERMCAST  v2.3   [BBS NODE 01]             |
+==================================================================+</pre>
<div class="header-row">
  <div class="board-name">&#9619;&#9618;&#9617; RETROTERMCAST BBS &#9617;&#9618;&#9619; <span class="live-indicator">&#9679;LIVE</span></div>
  <div class="clock" id="clock">UTC: --:--:--</div>
</div>
<div class="nav-tags" id="navTags"></div>
</header>

<main class="main-layout">

  <aside class="panel">
    <div class="panel-title">CHANNELS</div>
    <div id="channelList"></div>
  </aside>

  <section class="panel">
    <div class="panel-title">LIVE TRANSMISSION FEED <span id="filterIndicator" style="color: var(--muted); font-size: 11px;"></span></div>
    <div class="feed-container" id="feed">
      <div style="color: var(--muted); text-align: center; padding: 30px;">LOADING TRANSMISSIONS...</div>
    </div>
  </section>

  <aside class="panel">
    <div class="panel-title">TRANSMISSION COMPOSER</div>
    <div id="flashSlot"></div>
    <form id="composer">
      <div class="composer-field">
        <label>HANDLE: [max 16]</label>
        <input type="text" id="fAuthor" maxlength="16" required placeholder="ENTER HANDLE...">
      </div>
      <div class="composer-field">
        <label>CHANNEL:</label>
        <select id="fTag"></select>
      </div>
      <div class="composer-field">
        <label>COLOR:</label>
        <div class="color-radios" id="colorRadios">
          <span class="color-radio GREEN selected" data-color="GREEN">GREEN</span>
          <span class="color-radio AMBER" data-color="AMBER">AMBER</span>
          <span class="color-radio CYAN" data-color="CYAN">CYAN</span>
          <span class="color-radio WHITE" data-color="WHITE">WHITE</span>
          <span class="color-radio MAGENTA" data-color="MAGENTA">MAGENTA</span>
        </div>
      </div>
      <div class="composer-field">
        <label>MESSAGE: <span class="char-counter" id="charCounter">[000/140]</span></label>
        <textarea id="fBody" maxlength="140" required placeholder="TYPE TRANSMISSION..."></textarea>
      </div>
      <div class="composer-field">
        <label>&#9660; PREVIEW &#9660;</label>
        <div class="ascii-preview" id="preview"></div>
      </div>
      <button type="submit" class="broadcast-btn">[&#9654; BROADCAST &#9664;]</button>
    </form>
  </aside>

</main>

<footer class="status-footer">
  <span>[NODES: <b>1</b>]</span>
  <span>[MSGS: <b id="statMsgs">0</b>]</span>
  <span>[TAGS: <b id="statTags">0</b>]</span>
  <span>[<b id="statUptime">ONLINE SINCE 1993-01-01</b>]</span>
  <span>[PRESS F1 FOR HELP]</span>
</footer>

<script>
const COLOR_HEX = { GREEN:'#00ff66', AMBER:'#ffb000', CYAN:'#00e5ff', WHITE:'#e8f8e8', MAGENTA:'#ff44cc' };

const state = {
  currentTag: 'ALL',
  lastSince: '',
  knownIds: new Set(),
  selectedColor: 'GREEN',
  tags: [],
  msgCount: 0
};

function $(id) { return document.getElementById(id); }

function fmtTs(iso) {
  if (!iso) return '';
  const s = iso.replace('T', ' ');
  return s.length >= 19 ? s.substring(2, 19) : s;
}

function tickClock() {
  const d = new Date();
  const u = d.toISOString().substring(11, 19);
  $('clock').textContent = 'UTC: ' + u;
}
setInterval(tickClock, 1000); tickClock();

async function api(path, opts) {
  const res = await fetch(path, opts);
  return res.json();
}

async function loadStats() {
  const s = await api('/api/stats');
  $('statMsgs').textContent = s.total_transmissions;
  $('statTags').textContent = s.active_tags;
  $('statUptime').textContent = s.board_uptime_msg;
  state.msgCount = s.total_transmissions;
}

async function loadTags() {
  const r = await api('/api/tags');
  state.tags = r.tags;
  // header nav
  const nav = $('navTags');
  nav.innerHTML = '';
  const allP = document.createElement('span');
  allP.className = 'tag-pill' + (state.currentTag === 'ALL' ? ' active' : '');
  allP.textContent = '[ALL]';
  allP.onclick = () => setFilter('ALL');
  nav.appendChild(allP);
  r.tags.forEach(t => {
    const p = document.createElement('span');
    p.className = 'tag-pill' + (state.currentTag === t.name ? ' active' : '');
    p.textContent = '#' + t.name + ' (' + t.count + ')';
    p.style.color = COLOR_HEX[t.color] || '';
    p.onclick = () => setFilter(t.name);
    nav.appendChild(p);
  });
  // sidebar
  const list = $('channelList');
  list.innerHTML = '';
  const all = document.createElement('div');
  all.className = 'channel-row' + (state.currentTag === 'ALL' ? ' active' : '');
  all.innerHTML = '<span>[ALL CHANNELS]</span><span class="count">' + state.msgCount + '</span>';
  all.onclick = () => setFilter('ALL');
  list.appendChild(all);
  r.tags.forEach(t => {
    const row = document.createElement('div');
    row.className = 'channel-row' + (state.currentTag === t.name ? ' active' : '');
    const sw = '<span class="color-swatch" style="background:' + (COLOR_HEX[t.color]||'#fff') + '">&#9608;</span>';
    row.innerHTML = '<span>' + sw + '#' + t.name + '</span><span class="count">' + t.count + '</span>';
    row.onclick = () => setFilter(t.name);
    list.appendChild(row);
  });
  // composer dropdown
  const sel = $('fTag');
  const cur = sel.value;
  sel.innerHTML = '';
  r.tags.forEach(t => {
    const o = document.createElement('option');
    o.value = t.name; o.textContent = '#' + t.name;
    sel.appendChild(o);
  });
  if (cur) sel.value = cur;
}

function setFilter(tag) {
  state.currentTag = tag;
  state.knownIds.clear();
  $('filterIndicator').textContent = tag === 'ALL' ? '' : '[ FILTER: #' + tag + ' ]';
  loadFeed();
  loadTags();
}

function renderCard(tx, isNew) {
  const card = document.createElement('div');
  card.className = 'transmission-card';
  card.dataset.id = tx.id;
  const tagColor = (state.tags.find(t => t.name === tx.tag) || {}).color || 'WHITE';
  card.innerHTML =
    '<div class="tx-header">' +
      '<div>' +
        '<span class="tx-tag-badge" style="color:' + (COLOR_HEX[tagColor]||'') + ';border-color:' + (COLOR_HEX[tagColor]||'') + '">#' + tx.tag + '</span>' +
        '<span class="tx-author ' + tx.color + '">\u25C6 ' + escapeHtml(tx.author) + '</span>' +
        (isNew ? '<span class="new-badge">[NEW]</span>' : '') +
      '</div>' +
      '<div>' +
        '<span class="tx-meta">' + fmtTs(tx.created_at) + ' \u2022 #' + tx.id + '</span>' +
        '<button class="tx-delete" title="Delete">[x]</button>' +
      '</div>' +
    '</div>' +
    '<div class="tx-body">' + escapeHtml(tx.body) + '</div>' +
    '<div class="tx-divider">================================================================</div>';
  card.querySelector('.tx-delete').onclick = () => deleteTx(tx.id);
  card.querySelector('.tx-tag-badge').onclick = () => setFilter(tx.tag);
  if (isNew) {
    setTimeout(() => {
      const b = card.querySelector('.new-badge');
      if (b) b.remove();
    }, 10000);
  }
  return card;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, function(c) {
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];
  });
}

async function loadFeed() {
  const url = state.currentTag === 'ALL' ? '/api/transmissions?limit=30' : '/api/transmissions?tag=' + encodeURIComponent(state.currentTag) + '&limit=30';
  const r = await api(url);
  const feed = $('feed');
  feed.innerHTML = '';
  if (r.transmissions.length === 0) {
    feed.innerHTML = '<div style="color:var(--muted);text-align:center;padding:30px;">NO TRANSMISSIONS ON THIS CHANNEL</div>';
  }
  r.transmissions.forEach(tx => {
    state.knownIds.add(tx.id);
    feed.appendChild(renderCard(tx, false));
    if (tx.created_at > state.lastSince) state.lastSince = tx.created_at;
  });
}

async function pollLatest() {
  if (!state.lastSince) return;
  try {
    const r = await api('/api/feed/latest?since=' + encodeURIComponent(state.lastSince));
    const feed = $('feed');
    const fresh = r.transmissions.filter(tx => !state.knownIds.has(tx.id));
    if (fresh.length > 0) {
      fresh.reverse().forEach(tx => {
        if (state.currentTag !== 'ALL' && tx.tag !== state.currentTag) return;
        state.knownIds.add(tx.id);
        feed.prepend(renderCard(tx, true));
        if (tx.created_at > state.lastSince) state.lastSince = tx.created_at;
      });
      loadStats(); loadTags();
    }
  } catch(e) {}
}
setInterval(pollLatest, 5000);

async function deleteTx(id) {
  if (!confirm('Delete transmission #' + id + '?')) return;
  await api('/api/transmissions/' + id, { method: 'DELETE' });
  state.knownIds.delete(id);
  loadFeed(); loadStats(); loadTags();
}

// Composer
function updatePreview() {
  const author = ($('fAuthor').value || 'HANDLE').substring(0, 16);
  const body = $('fBody').value || 'YOUR MESSAGE...';
  const tag = $('fTag').value || 'MISC';
  const W = 48;
  function pad(s, n) { s = String(s); return s.length >= n ? s.substring(0, n) : s + ' '.repeat(n - s.length); }
  function wrap(text, w) {
    const words = text.split(/\s+/);
    const lines = []; let cur = '';
    for (const w0 of words) {
      if ((cur + ' ' + w0).trim().length > w) { if (cur) lines.push(cur); cur = w0; }
      else cur = (cur + ' ' + w0).trim();
    }
    if (cur) lines.push(cur);
    return lines.length ? lines : [''];
  }
  const top = '+' + '-'.repeat(W-2) + '+';
  const hdr = '| * ' + pad(author + '  #' + tag, W-5) + '|';
  const sep = '+' + '='.repeat(W-2) + '+';
  const bodyLines = wrap(body, W-4).map(l => '| ' + pad(l, W-3) + '|');
  const bot = '+' + '-'.repeat(W-2) + '+';
  const lines = [top, hdr, sep, ...bodyLines, bot];
  const preview = $('preview');
  preview.textContent = lines.join('\n');
  preview.style.color = COLOR_HEX[state.selectedColor] || COLOR_HEX.GREEN;
  const len = $('fBody').value.length;
  const c = $('charCounter');
  c.textContent = '[' + String(len).padStart(3,'0') + '/140]';
  c.className = 'char-counter' + (len > 120 ? ' warn' : '') + (len >= 140 ? ' danger' : '');
}

$('fAuthor').addEventListener('input', updatePreview);
$('fBody').addEventListener('input', updatePreview);
$('fTag').addEventListener('change', updatePreview);

document.querySelectorAll('.color-radio').forEach(el => {
  el.addEventListener('click', () => {
    document.querySelectorAll('.color-radio').forEach(x => x.classList.remove('selected'));
    el.classList.add('selected');
    state.selectedColor = el.dataset.color;
    updatePreview();
  });
});

$('composer').addEventListener('submit', async (e) => {
  e.preventDefault();
  const payload = {
    author: $('fAuthor').value.trim(),
    body: $('fBody').value.trim(),
    tag: $('fTag').value,
    color: state.selectedColor
  };
  if (!payload.author || !payload.body) return;
  const r = await fetch('/api/transmissions', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify(payload)
  });
  const d = await r.json();
  if (d.transmission) {
    $('flashSlot').innerHTML = '<div class="flash-msg">** TRANSMISSION SENT **</div>';
    setTimeout(() => $('flashSlot').innerHTML = '', 3000);
    $('fBody').value = '';
    updatePreview();
    loadFeed(); loadStats(); loadTags();
  } else {
    alert('Error: ' + (d.error || 'Failed to send'));
  }
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'F1') {
    e.preventDefault();
    alert('RETROTERMCAST BBS HELP\n\n* Click channels to filter feed\n* Type a transmission in the composer\n* Watch the ASCII preview update live\n* [BROADCAST] to send\n* [x] to delete a transmission\n* New posts appear at top with [NEW] badge\n\nEnjoy the board!');
  }
});

// init
(async () => {
  await loadStats();
  await loadTags();
  await loadFeed();
  updatePreview();
})();
</script>

</body>
</html>"""

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)