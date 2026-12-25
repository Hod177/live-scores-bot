# live-scores-bot

Live Premier League scores → Telegram.  
**No host lock-in** — same code on Railway, Render, Fly, VPS, or your PC.

## Posts

- 🟢 Kick-off  
- ⚽ Score updates  
- ⏸ Half-time  
- ▶️ Second half  
- 🏁 Full-time  

## Required env vars

```text
KICKOFF_API_KEY=...
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHANNELS=@sky_sports_goals
```

Optional: `LEAGUE_ID=39`, `CHECK_INTERVAL=45`

---

## 1) Railway (recommended)

1. [railway.app](https://railway.app) → login with GitHub  
2. **New Project** → **Deploy from GitHub repo** → `Hod177/live-scores-bot`  
3. Service → **Variables** → add the three required vars  
4. **Settings** → **Start Command**:

```text
python main.py
```

5. Open **Deployments → Logs**. Expect:

```text
📊 Live Scores Bot · Premier League
```

This is a **worker** (not a website). No public URL needed.

---

## 2) Render

- New **Background Worker**  
- Connect repo `Hod177/live-scores-bot`  
- Build: `pip install -r requirements.txt`  
- Start: `python main.py`  
- Same env vars  

Or use included `render.yaml`.

---

## 3) Any VPS / PC

```bash
git clone https://github.com/Hod177/live-scores-bot.git
cd live-scores-bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export KICKOFF_API_KEY=...
export TELEGRAM_BOT_TOKEN=...
export TELEGRAM_CHANNELS=@sky_sports_goals

python main.py
```

Keep it running with `tmux`, `systemd`, or Docker:

```bash
docker build -t live-scores-bot .
docker run -d --env-file .env --name scores live-scores-bot
```

---

## Docker (optional)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .
CMD ["python", "main.py"]
```

## Notes

- KickoffAPI free = 100 req/day. `CHECK_INTERVAL=45` uses ~2 calls per poll.  
- State file may reset on redeploy (ephemeral disk) — may re-notify once.  
- Bot must be **admin** of the Telegram channel.  

## License

MIT
