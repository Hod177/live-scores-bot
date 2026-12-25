#!/usr/bin/env python3
"""
Live Scores Bot — Premier League → Telegram

Runs anywhere: Railway, Render, Fly, VPS, or your PC.
Only needs Python 3.10+, requests, and env vars.

Posts: kick-off, score changes, HT, second half, FT.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

# ==================== CONFIG ====================
KICKOFF_API_KEY = os.getenv("KICKOFF_API_KEY", "").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHANNELS = [
    ch.strip()
    for ch in os.getenv("TELEGRAM_CHANNELS", "").split(",")
    if ch.strip()
]
LEAGUE_ID = os.getenv("LEAGUE_ID", "39").strip()
CHECK_INTERVAL = max(15, int(os.getenv("CHECK_INTERVAL", "45")))
# Prefer writable dir: Railway/Render often have ephemeral /app; /tmp always works
_default_state = os.getenv("STATE_FILE") or str(Path("/tmp") / "scores_state.json")
if os.getenv("STATE_FILE"):
    STATE_FILE = os.getenv("STATE_FILE", "scores_state.json")
else:
    # try local dir first, fall back to /tmp
    local = Path("scores_state.json")
    try:
        local.write_text("{}") if not local.exists() else None
        STATE_FILE = str(local.resolve())
    except OSError:
        STATE_FILE = _default_state
# ================================================


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S UTC")


def load_state() -> dict[str, Any]:
    path = Path(STATE_FILE)
    if not path.exists():
        return {"fixtures": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("fixtures", {})
            return data
    except (OSError, json.JSONDecodeError, TypeError) as e:
        print(f"[{utc_now()}] Warning: could not load state: {e}")
    return {"fixtures": {}}


def save_state(state: dict[str, Any]) -> None:
    try:
        Path(STATE_FILE).write_text(json.dumps(state), encoding="utf-8")
    except OSError as e:
        print(f"[{utc_now()}] Warning: could not save state: {e}")


def telegram_post(
    method: str, payload: dict[str, Any], timeout: int = 20, retries: int = 2
) -> tuple[bool, Any]:
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/{method}"
    last_error: Any = None
    for attempt in range(retries + 1):
        try:
            r = requests.post(url, json=payload, timeout=timeout)
            data = r.json() if r.content else {}
            if r.ok and data.get("ok"):
                return True, data
            last_error = data.get("description") or r.text
            if r.status_code == 429:
                retry_after = int(r.headers.get("Retry-After", 5))
                print(f"[{utc_now()}] Telegram rate limit, sleep {retry_after}s")
                time.sleep(retry_after)
                continue
            if 400 <= r.status_code < 500 and r.status_code != 429:
                break
        except requests.RequestException as e:
            last_error = str(e)
        if attempt < retries:
            time.sleep(1.5 * (attempt + 1))
    return False, last_error


def send_message(text: str) -> None:
    for channel in TELEGRAM_CHANNELS:
        ok, result = telegram_post(
            "sendMessage",
            {
                "chat_id": channel,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
        )
        if ok:
            print(f"[{utc_now()}] ✅ Sent to {channel}")
        else:
            print(f"[{utc_now()}] ❌ Failed {channel}: {result}")


def kickoff_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    try:
        r = requests.get(
            f"https://api.kickoffapi.com{path}",
            headers={"x-api-key": KICKOFF_API_KEY},
            params=params or {},
            timeout=25,
        )
        if r.status_code == 429:
            retry = int(r.headers.get("Retry-After", 60))
            print(f"[{utc_now()}] KickoffAPI rate limit, sleep {retry}s")
            time.sleep(retry)
            return None
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"[{utc_now()}] KickoffAPI error: {e}")
        return None


def snapshot(fx: dict[str, Any]) -> dict[str, Any]:
    status = fx.get("status") or {}
    score = fx.get("score") or {}
    return {
        "short": status.get("short") or "",
        "elapsed": status.get("elapsed"),
        "home": score.get("home"),
        "away": score.get("away"),
    }


def format_scoreline(
    home: str, away: str, hs: Any, aws: Any, short: str, elapsed: Any
) -> str:
    score = f"{hs if hs is not None else 0}–{aws if aws is not None else 0}"
    clock = ""
    if short in ("1H", "2H", "ET") and elapsed is not None:
        clock = f" · {elapsed}'"
    elif short == "HT":
        clock = " · HT"
    elif short == "FT":
        clock = " · FT"
    elif short in ("AET", "PEN"):
        clock = f" · {short}"
    return f"<b>{home}</b> {score} <b>{away}</b>{clock}"


def process_live(state: dict[str, Any]) -> dict[str, Any]:
    data = kickoff_get(
        "/api/v2/fixtures",
        {"live": "all", "league": LEAGUE_ID, "limit": 50},
    )
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_data = kickoff_get(
        "/api/v2/fixtures",
        {"league": LEAGUE_ID, "date": today, "limit": 40},
    )

    by_id: dict[str, dict[str, Any]] = {}
    for fx in (today_data or {}).get("data") or []:
        fid = str(fx.get("id") or "")
        if fid:
            by_id[fid] = fx
    for fx in (data or {}).get("data") or []:
        fid = str(fx.get("id") or "")
        if fid:
            by_id[fid] = fx

    if not by_id:
        print(f"[{utc_now()}] No PL fixtures today / live")
        return state

    print(f"[{utc_now()}] Tracking {len(by_id)} fixture(s)")
    stored: dict[str, Any] = state.setdefault("fixtures", {})

    for fid, fx in by_id.items():
        home = (fx.get("home") or {}).get("name") or "Home"
        away = (fx.get("away") or {}).get("name") or "Away"
        snap = snapshot(fx)
        prev = stored.get(fid) or {}

        short = snap["short"]
        prev_short = prev.get("short") or ""
        hs, aws = snap["home"], snap["away"]
        prev_hs, prev_aws = prev.get("home"), prev.get("away")
        elapsed = snap["elapsed"]
        line = format_scoreline(home, away, hs, aws, short, elapsed)

        if short == "1H" and prev_short in ("", "NS", "TBD", "PST"):
            if not prev.get("ko_sent"):
                send_message(f"🟢 <b>KICK-OFF</b> · Premier League\n\n{line}")
                snap["ko_sent"] = True
                time.sleep(0.8)

        if short in ("1H", "2H", "ET", "PEN", "HT") and prev:
            if (hs, aws) != (prev_hs, prev_aws) and (
                prev_hs is not None or prev_aws is not None
            ):
                send_message(
                    f"⚽ <b>GOAL / SCORE UPDATE</b> · Premier League\n\n{line}"
                )
                time.sleep(0.8)

        if short == "HT" and prev_short != "HT":
            send_message(f"⏸ <b>HALF-TIME</b> · Premier League\n\n{line}")
            time.sleep(0.8)

        if short == "2H" and prev_short == "HT":
            send_message(f"▶️ <b>SECOND HALF</b> · Premier League\n\n{line}")
            time.sleep(0.8)

        if short in ("FT", "AET", "PEN") and prev_short not in ("FT", "AET", "PEN"):
            send_message(f"🏁 <b>FULL-TIME</b> · Premier League\n\n{line}")
            time.sleep(0.8)

        if prev.get("ko_sent") or snap.get("ko_sent"):
            snap["ko_sent"] = True
        stored[fid] = snap

    if len(stored) > 80:
        for k in list(stored.keys())[:-80]:
            del stored[k]

    save_state(state)
    return state


def main() -> None:
    print("=" * 56)
    print("📊 Live Scores Bot · Premier League")
    print(f"Python {sys.version.split()[0]} · state={STATE_FILE}")
    print("=" * 56)
    print(f"League id: {LEAGUE_ID}")
    print(f"Channels: {TELEGRAM_CHANNELS or '(none)'}")
    print(f"Poll every {CHECK_INTERVAL}s")
    print("=" * 56)

    if not KICKOFF_API_KEY:
        print("❌ Set KICKOFF_API_KEY")
        sys.exit(1)
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNELS:
        print("❌ Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNELS")
        sys.exit(1)

    state = load_state()
    print(f"Loaded state for {len(state.get('fixtures', {}))} fixture(s)")

    while True:
        try:
            state = process_live(state)
        except Exception as e:
            print(f"[{utc_now()}] Error in main loop: {e}")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
