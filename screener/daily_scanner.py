import os
import sys
import pandas as pd
import argparse
from datetime import datetime, timedelta
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 1. SETUP
sys.stdout.reconfigure(encoding='utf-8')
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

ENV_PATH = os.path.join(parent_dir, '.env')
if os.path.exists(ENV_PATH):
    load_dotenv(ENV_PATH)
else:
    print("❌ Error: .env file missing.")
    sys.exit(1)

from SmartApi import SmartConnect
from backend.database.connection import SessionLocal, engine
from backend.database.models import StocksMaster, ShortlistedUniverse, Base

# 2. PARSE ARGUMENTS
parser = argparse.ArgumentParser()
parser.add_argument('--dma', type=int, default=200)
parser.add_argument('--min_price', type=float, default=50.0)
parser.add_argument('--min_vol', type=int, default=100000)
parser.add_argument('--strict_gap', type=float, default=1.10)
parser.add_argument('--loose_gap', type=float, default=1.05)
args = parser.parse_args()


# 3. HELPER: Fetch Candles
def get_historical_data(smart_api, token):
    try:
        days = args.dma + 100  # Fetch extra buffer
        from_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M')
        to_date = datetime.now().strftime('%Y-%m-%d %H:%M')

        data = smart_api.getCandleData({
            "exchange": "NSE",
            "symboltoken": token,
            "interval": "ONE_DAY",
            "fromdate": from_date,
            "todate": to_date
        })
        if data['status'] and data['data']:
            df = pd.DataFrame(data['data'], columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['close'] = df['close'].astype(float)
            df['volume'] = df['volume'].astype(int)
            return df
    except:
        pass
    return None


def run_scan():
    print(f"⚙️ CONFIG: DMA={args.dma} | MinVol={args.min_vol}")
    print("🚀 STARTING DEBUG SCAN (Printing first 5 failures)...")

    # LOGIN
    api_key = os.getenv("ANGEL_API_KEY")
    client_code = os.getenv("ANGEL_CLIENT_CODE")
    pin = os.getenv("ANGEL_PASSWORD")
    totp_key = os.getenv("ANGEL_TOTP_TOKEN")

    if not all([api_key, client_code, totp_key]): return

    import pyotp
    try:
        smart_api = SmartConnect(api_key=api_key)
        totp = pyotp.TOTP(totp_key).now()
        data = smart_api.generateSession(client_code, pin, totp)
        if not data['status']: return
    except Exception as e:
        return

    # DB SETUP
    db = SessionLocal()
    stocks = db.query(StocksMaster).all()
    print(f"📊 Analyzing {len(stocks)} stocks...\n")

    shortlisted_count = 0
    debug_printed = 0

    for stock in stocks:
        df = get_historical_data(smart_api, stock.token)

        if df is not None and not df.empty:
            # CHECK 1: Data Length
            if len(df) < args.dma:
                if debug_printed < 5:
                    print(f"⚠️ {stock.symbol}: Not enough data ({len(df)} candles) for {args.dma} DMA.")
                    debug_printed += 1
                continue

            # CHECK 2: Volume
            avg_vol = df['volume'].tail(5).mean()
            if avg_vol < args.min_vol:
                if debug_printed < 5:
                    print(f"⚠️ {stock.symbol}: Low Volume ({int(avg_vol)})")
                    debug_printed += 1
                continue

            # CHECK 3: Calculations
            df['SMA'] = df['close'].rolling(window=args.dma).mean()
            current_close = df['close'].iloc[-1]
            current_sma = df['SMA'].iloc[-1]

            if pd.isna(current_sma): continue

            # Ratio Logic
            ratio = current_sma / current_close

            # DEBUG PRINT (Show us the math!)
            if debug_printed < 10:
                print(f"🔎 {stock.symbol}: Price={current_close} | DMA={current_sma:.2f} | Ratio={ratio:.2f}")
                if ratio < args.loose_gap:
                    print(f"   ❌ REJECTED: Needs Ratio > {args.loose_gap}")
                debug_printed += 1

            # THE SELECTION
            reason = None
            if ratio >= args.strict_gap:
                reason = "Tier 1 (Deep Value)"
            elif ratio >= args.loose_gap:
                reason = "Tier 2 (Moderate Value)"

            if reason:
                print(f"✅ MATCH FOUND: {stock.symbol} !!!!!!!!!!!!!!!!!!!")
                existing = db.query(ShortlistedUniverse).filter_by(symbol=stock.symbol).first()
                if not existing:
                    entry = ShortlistedUniverse(
                        symbol=stock.symbol,
                        closing_price=current_close,
                        reason=f"{reason} (Ratio: {ratio:.2f})",
                        added_at=datetime.now()
                    )
                    db.add(entry)
                    shortlisted_count += 1

    db.commit()
    db.close()
    print(f"\n🏁 SCAN COMPLETE. Found {shortlisted_count} stocks.")


if __name__ == "__main__":
    run_scan()