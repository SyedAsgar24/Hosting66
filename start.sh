#!/bin/bash
# 👑 VIP HOSTING BOT - ek command me chalao:  bash start.sh
cd "$(dirname "$0")"
echo "👑 VIP HOSTING BOT shuru ho raha hai..."
if command -v pkg >/dev/null 2>&1; then
  pkg install -y python >/dev/null 2>&1
  termux-wake-lock 2>/dev/null
fi
pip install -r requirements.txt
python bot.py
