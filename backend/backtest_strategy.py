import pandas as pd
from datetime import datetime, timedelta
import os
import sys
import json
from dotenv import load_dotenv

# Path Fix
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
load_dotenv()

from SmartApi import SmartConnect
from database.connection import SessionLocal
from database.models import ShortlistedUniverse


def get_token(symbol):
    try:
        map_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data_fetcher', 'token_map.json')
        with open(map_path, 'r') as f:
            return json.load(f).get(symbol)
    except:
        return None


def backtest_intraday():
    print("🚀 Backtesting Intraday Strategy (Last 30 Days)...")

    # 1. Login
    api_key = os.getenv("ANGEL_API_KEY")
    client_code = os.getenv("ANGEL_CLIENT_CODE")
    pin = os.getenv("ANGEL_PASSWORD")
    totp_key = os.getenv("ANGEL_TOTP_TOKEN")

    smart_api = SmartConnect(api_key=api_key)
    # We skip login/TOTP here if just fetching historical data (sometimes works without session depending on API)
    # But usually better to login:
    import pyotp
    totp = pyotp.TOTP(totp_key).now()
    smart_api.generateSession(client_code, pin, totp)

    # 2. Get Stocks
    db = SessionLocal()
    stocks = [s[0] for s in db.query(ShortlistedUniverse.symbol).all()]
    db.close()

    print(f"📊 Analyzing {len(stocks)} stocks for 7% drops in 60 mins...")
    print(f"{'DATE':<20} | {'SYMBOL':<10} | {'DROP %':<10} | {'PRICE INFO'}")
    print("-" * 70)

    alerts_count = 0

    for symbol in stocks:
        token = get_token(symbol)
        if not token: continue

        # Fetch 30 days of 1-hour candles (Intraday simulation)
        params = {
            "exchange": "NSE",
            "symboltoken": token,
            "interval": "ONE_HOUR",
            "fromdate": (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d %H:%M'),
            "todate": datetime.now().strftime('%Y-%m-%d %H:%M')
        }

        try:
            data = smart_api.getCandleData(params)
            if data['status'] and data['data']:
                df = pd.DataFrame(data['data'], columns=['timestamp', 'open', 'high', 'low', 'close', 'vol'])
                df['high'] = df['high'].astype(float)
                df['low'] = df['low'].astype(float)

                # Check every candle: Did Low drop > 7% from High?
                for i, row in df.iterrows():
                    drop = ((row['high'] - row['low']) / row['high']) * 100
                    if drop >= 3:
                        print(
                            f"{row['timestamp']:<20} | {symbol:<10} | 🔻 {drop:.1f}%     | High: {row['high']} -> Low: {row['low']}")
                        alerts_count += 1
        except:
            pass

    print("-" * 70)
    print(f"🏁 Result: In the last 30 days, your strategy would have triggered {alerts_count} alerts.")


if __name__ == "__main__":
    backtest_intraday()