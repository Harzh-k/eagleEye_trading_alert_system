import os
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV
from backend.database.connection import SessionLocal
from backend.database.models import AlertLogs, ShortlistedUniverse, StocksMaster
from datetime import datetime
import requests

# Load IDs from .env
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def send_alert(symbol, drop_pct, price):
    msg = f"⚠️ *ALERT: {symbol}*\nDrop: {drop_pct}%\nPrice: ₹{price}\nTime: {datetime.now().strftime('%H:%M:%S')}"
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"})


def on_data(wsapp, msg):
    """Processes every price tick from Angel One"""
    # Angel One sends ticks in a list/dict format
    symbol_token = msg.get('token')
    ltp = float(msg.get('last_traded_price', 0)) / 100  # Convert paisa to rupees

    # logic: Check if LTP is 7%, 8%, 9%, or 10% below reference
    # (We will query your database here to compare against 'today_open' or 'prev_close')
    print(f"Tick received for {symbol_token}: {ltp}")


def start_monitoring(auth_token, feed_token):
    api_key = os.getenv("ANGEL_API_KEY")
    client_code = os.getenv("ANGEL_CLIENT_CODE")

    sws = SmartWebSocketV2(auth_token, api_key, client_code, feed_token)

    def on_open(wsapp):
        # Sample: Subscribe to RELIANCE (Token 2885)
        correlation_id = "trading_agent_1"
        action = 1  # Subscribe
        mode = 1  # LTP mode
        tokens = [{"exchangeType": 1, "tokens": ["2885"]}]
        sws.subscribe(correlation_id, mode, tokens)

    sws.on_open = on_open
    sws.on_data = on_data
    sws.connect()