# Deploy live-scores-bot on any Linux VPS

## Docker Compose

```bash
git clone https://github.com/Hod177/live-scores-bot.git && cd live-scores-bot
mkdir -p data
cp .env.example .env && nano .env
docker compose up -d --build
docker compose logs -f
```

## systemd

```bash
sudo useradd -r -m -d /opt/live-scores-bot -s /bin/bash bot || true
sudo git clone https://github.com/Hod177/live-scores-bot.git /opt/live-scores-bot
cd /opt/live-scores-bot
sudo -u bot python3 -m venv .venv
sudo -u bot .venv/bin/pip install -r requirements.txt
sudo -u bot cp .env.example .env && sudo -u bot nano .env
sudo cp deploy/live-scores-bot.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now live-scores-bot
sudo journalctl -u live-scores-bot -f
```

Required env: `KICKOFF_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNELS`.
