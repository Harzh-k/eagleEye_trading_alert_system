import os
import sys
import requests
import json
from sqlalchemy.orm import sessionmaker

# --- SETUP PATHS ---
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from database.connection import SessionLocal, engine
from database.models import StocksMaster, Base

# Angel One Instrument List URL
INSTRUMENT_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"


def sync_tokens():
    print("⏳ Downloading Instrument List from Angel One...")
    try:
        response = requests.get(INSTRUMENT_URL)
        data = response.json()
    except Exception as e:
        print(f"❌ Download Failed: {e}")
        return

    print("✅ Download Complete. Building Map...")

    # Create a Dictionary: { "RELIANCE": "2885", "TCS": "11536" ... }
    # Filter only for NSE Equity
    symbol_map = {}
    for item in data:
        if item['exch_seg'] == 'NSE' and '-EQ' in item['symbol']:
            # Angel symbols look like 'RELIANCE-EQ'. We strip '-EQ'.
            clean_sym = item['symbol'].replace('-EQ', '')
            symbol_map[clean_sym] = item['token']

    # Connect to DB
    session = SessionLocal()
    stocks = session.query(StocksMaster).all()

    print(f"🔄 Updating Tokens for {len(stocks)} stocks in database...")

    updated_count = 0
    not_found = []

    for stock in stocks:
        # Match Symbol to Token
        if stock.symbol in symbol_map:
            stock.token = symbol_map[stock.symbol]
            updated_count += 1
        else:
            not_found.append(stock.symbol)

    session.commit()
    session.close()

    print(f"🎉 Success! Updated {updated_count} stocks with Tokens.")
    if not_found:
        print(f"⚠️ Could not find tokens for: {not_found}")


if __name__ == "__main__":
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    sync_tokens()