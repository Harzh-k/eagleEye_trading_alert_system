import time
import sys
import os
import json
import winsound
import requests
import pyotp
import socket
import yfinance as yf
from urllib3.exceptions import NewConnectionError, MaxRetryError
from datetime import datetime, timedelta, time as dtime
from dotenv import load_dotenv
from sqlalchemy import desc

# 1. PATH SETUP
sys.stdout.reconfigure(encoding='utf-8')
current_script_path = os.path.abspath(__file__)
backend_dir = os.path.dirname(current_script_path)
project_root = os.path.dirname(backend_dir)
sys.path.append(project_root)

env_path = os.path.join(project_root, '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)

# 2. IMPORTS
from SmartApi import SmartConnect
from database.connection import SessionLocal
from database.models import ShortlistedUniverse, StocksMaster, PriceLogs, AlertLogs

CONFIG_FILE = os.path.join(project_root, "bot_config.json")


# 3. HELPER FUNCTIONS
def get_config():
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except:
        return {"drop_threshold": 3.0, "lookback_minutes": 20, "sound": True}


def is_market_open():
    """Checks if current time is between 09:00 AM and 03:30 PM."""
    now = datetime.now().time()
    market_start = dtime(9, 0)
    market_end = dtime(15, 30)
    return market_start <= now <= market_end


def send_telegram_msg(message):
    try:
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        chat_id = os.getenv("TELEGRAM_CHAT_ID")
        if token and chat_id:
            requests.get(f"https://api.telegram.org/bot{token}/sendMessage",
                         params={"chat_id": chat_id, "text": message}, timeout=5)
    except:
        pass


# --- 🛡️ ROBUST LOGIN (With Retry & Backoff) ---
def login_to_angel_with_retry(max_retries=5):
    api_key = os.getenv("ANGEL_API_KEY")
    client_code = os.getenv("ANGEL_CLIENT_CODE")
    pin = os.getenv("ANGEL_PASSWORD")
    totp_key = os.getenv("ANGEL_TOTP_TOKEN")

    if not all([api_key, client_code, pin, totp_key]):
        print("❌ CRITICAL: Missing credentials in .env file.")
        return None

    for attempt in range(max_retries):
        try:
            smart_api = SmartConnect(api_key=api_key)
            totp = pyotp.TOTP(totp_key).now()
            data = smart_api.generateSession(client_code, pin, totp)
            if data['status']:
                print("   ✅ Angel One Login Success!")
                return smart_api
            else:
                print(f"   ⚠️ Login Failed: {data['message']}")

        except (requests.exceptions.ConnectionError, socket.error, ConnectionResetError) as e:
            wait_time = (attempt + 1) * 5
            print(f"   🔌 Connection Error (Attempt {attempt + 1}/{max_retries}): Waiting {wait_time}s...")
            time.sleep(wait_time)

        except Exception as e:
            print(f"   ⚠️ Angel Login Error (Attempt {attempt + 1}): {e}")
            time.sleep(2)

    return None


# --- 🚜 BACKUP FETCH FUNCTION (Yahoo) ---
def fetch_yahoo_price(symbol):
    try:
        # Yahoo needs '.NS' for NSE stocks (e.g., RELIANCE.NS)
        yahoo_sym = f"{symbol}.NS"
        stock = yf.Ticker(yahoo_sym)
        data = stock.history(period="1d", interval="1m")

        if not data.empty:
            current_price = data['Close'].iloc[-1]
            return float(current_price)
    except Exception:
        pass
    return None


# 4. MAIN MONITOR ENGINE
def start_monitor():
    print("=========================================")
    print("🦅 EAGLE EYE: HYBRID ENGINE (ANGEL + YAHOO)")
    print("=========================================")

    # Initial Login
    smart_api = login_to_angel_with_retry()
    using_backup = False

    if not smart_api:
        print("⚠️ Angel Login Failed. Running on BACKUP MODE (Yahoo Only) 🚜")
        using_backup = True

    # Cache
    day_alert_cache = set()
    sniper_alert_cache = {}

    # Load Cache from DB
    db = SessionLocal()
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    existing_alerts = db.query(AlertLogs).filter(AlertLogs.timestamp >= today_start).all()
    for a in existing_alerts:
        if a.alert_type == "OPEN_GAP":
            day_alert_cache.add(f"{a.symbol}_{a.timestamp.date()}")
        elif a.alert_type == "INTRADAY_DROP":
            sniper_alert_cache[a.symbol] = a.timestamp
    db.close()

    while True:
        try:
            config = get_config()
            DROP_PCT = float(config.get("drop_threshold", 3.0))
            LOOKBACK = int(config.get("lookback_minutes", 20))
            COOLDOWN = LOOKBACK
            SOUND = config.get("sound", True)

            # Check Market Hours
            if not is_market_open():
                print(f"🌙 Market Closed. Sleeping...")
                time.sleep(300)
                continue

            db = SessionLocal()
            watchlist = db.query(ShortlistedUniverse, StocksMaster.token) \
                .outerjoin(StocksMaster, ShortlistedUniverse.symbol == StocksMaster.symbol) \
                .all()

            timestamp = datetime.now()

            if watchlist:
                mode_icon = "🚜 BACKUP" if using_backup else "🚀 ANGEL"
                print(f"\n🔍 Scanning {len(watchlist)} Stocks | Mode: {mode_icon} | Window: {LOOKBACK}m")

                for item in watchlist:
                    stock_data = item[0]
                    token = item[1]
                    sym = stock_data.symbol

                    if not token or token == "None": continue
                    db_prev_close = float(stock_data.closing_price) if stock_data.closing_price else 0.0

                    curr = 0.0
                    api_prev_close = 0.0

                    # --- HYBRID FETCH LOGIC ---
                    fetched_success = False

                    # 1. Try Angel One (Primary)
                    if not using_backup and smart_api:
                        try:
                            resp = smart_api.ltpData("NSE", sym, token)
                            if resp and resp['status']:
                                curr = float(resp['data']['ltp'])
                                api_prev_close = float(resp['data']['close'])
                                fetched_success = True
                            else:
                                raise Exception("Angel Data Invalid")
                        except Exception as e:
                            print(f"   ⚠️ Angel Failed for {sym}. Switching to Yahoo...")
                            using_backup = True

                            # 2. Try Yahoo Finance (Backup)
                    if (using_backup or not fetched_success):
                        y_price = fetch_yahoo_price(sym)
                        if y_price:
                            curr = y_price
                            api_prev_close = db_prev_close  # Keep old prev close
                            fetched_success = True

                    # --- ANALYSIS LOGIC ---
                    if fetched_success and curr > 0:

                        # Update DB Prev Close
                        if api_prev_close > 0 and db_prev_close != api_prev_close:
                            stock_data.closing_price = api_prev_close
                            db.commit()
                            db_prev_close = api_prev_close

                        db.add(PriceLogs(symbol=sym, price=curr, timestamp=timestamp))
                        status_msg = "   "

                        # A. DAY DROP (Once Per Day)
                        if db_prev_close > 0:
                            day_change = ((curr - db_prev_close) / db_prev_close) * 100
                            if day_change <= -DROP_PCT:
                                cache_key = f"{sym}_{timestamp.date()}"
                                if cache_key not in day_alert_cache:
                                    msg = f"📉 DAY DROP: {sym} is down {day_change:.2f}%"
                                    print(f"   🔥 {msg}")
                                    if SOUND: winsound.Beep(1000, 500)
                                    send_telegram_msg(msg)
                                    db.add(AlertLogs(symbol=sym, alert_type="OPEN_GAP", percent_drop=abs(day_change),
                                                     window_minutes=0, reference_price=db_prev_close,
                                                     current_price=curr,
                                                     timestamp=timestamp, message=msg))
                                    day_alert_cache.add(cache_key)
                                    status_msg = "⚠️ DAY"

                        # B. SNIPER DROP (Smart Cooldown)
                        target_time = timestamp - timedelta(minutes=LOOKBACK)
                        old_record = db.query(PriceLogs).filter(PriceLogs.symbol == sym) \
                            .filter(PriceLogs.timestamp <= target_time) \
                            .order_by(desc(PriceLogs.timestamp)).first()

                        if old_record and old_record.price > 0:
                            # 🛠️ FIX: Force float conversion
                            old_price = float(old_record.price)

                            intra_change = ((curr - old_price) / old_price) * 100
                            if intra_change <= -DROP_PCT:
                                last_alert_time = sniper_alert_cache.get(sym)
                                if not last_alert_time or (timestamp > last_alert_time + timedelta(minutes=COOLDOWN)):
                                    msg = f"⚡ RAPID FALL: {sym} fell {intra_change:.2f}% in {LOOKBACK}m"
                                    print(f"   🔥 {msg}")
                                    if SOUND: winsound.Beep(1000, 500)
                                    send_telegram_msg(msg)
                                    db.add(AlertLogs(symbol=sym, alert_type="INTRADAY_DROP",
                                                     percent_drop=abs(intra_change),
                                                     window_minutes=LOOKBACK, reference_price=old_price,
                                                     current_price=curr,
                                                     timestamp=timestamp, message=msg))
                                    sniper_alert_cache[sym] = timestamp
                                    status_msg = "⚠️ SNIPER"

                        print(f"{status_msg} ✅ {sym:<10} ₹{curr}")

                db.commit()
            db.close()

            # Periodically try to restore Angel
            if using_backup:
                print("   🔄 Attempting to restore Angel Connection...")
                new_session = login_to_angel_with_retry(max_retries=1)
                if new_session:
                    smart_api = new_session
                    using_backup = False
                    print("   🎉 Angel Connection Restored!")

        except Exception as e:
            print(f"❌ Main Loop Error: {e}")

        time.sleep(60)


if __name__ == "__main__":
    start_monitor()