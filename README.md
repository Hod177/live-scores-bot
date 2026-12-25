# live-scores-bot

Telegram bot for **live Premier League scores** via [KickoffAPI](https://kickoffapi.com).

Posts:

| Event | Example |
|-------|---------|
| Kick-off | 🟢 KICK-OFF · Arsenal 0–0 Chelsea |
| Score update | ⚽ GOAL / SCORE UPDATE · Arsenal 1–0 Chelsea · 34' |
| Half-time | ⏸ HALF-TIME · Arsenal 1–0 Chelsea · HT |
| Second half | ▶️ SECOND HALF · Arsenal 1–0 Chelsea |
| Full-time | 🏁 FULL-TIME · Arsenal 2–1 Chelsea · FT |

## Env vars

| Variable | Required | Description |
|----------|----------|-------------|
| `KICKOFF_API_KEY` | yes | Free key from [kickoffapi.com](https://kickoffapi.com) |
| `TELEGRAM_BOT_TOKEN` | yes | BotFather token |
| `TELEGRAM_CHANNELS` | yes | `@channel` or chat id (comma-separated) |
| `LEAGUE_ID` | no | Default `39` (Premier League) |
| `CHECK_INTERVAL` | no | Seconds (default `45`) |

## Railway deploy

1. New Project → GitHub → `Hod177/live-scores-bot`
2. Variables: `KICKOFF_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNELS=@sky_sports_goals`, `CHECK_INTERVAL=45`
3. Start command: `python main.py`
4. Logs should show: `📊 Live Scores Bot · Premier League`

**Free KickoffAPI tip:** 100 req/day. Each poll uses ~2 requests. `CHECK_INTERVAL=45` ≈ 2 requests/45s → use mainly on match days.

## Local

```bash
export KICKOFF_API_KEY=...
export TELEGRAM_BOT_TOKEN=...
export TELEGRAM_CHANNELS=@sky_sports_goals
pip install -r requirements.txt
python main.py
```

## License

MIT
