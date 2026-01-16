import requests
import json
import os
import sys

# --- 1. PATH FIX (Critical) ---
# This adds 'trading_agent_project' (the parent folder) to Python's visibility list
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# --- 2. CORRECT IMPORTS FOR YOUR STRUCTURE ---
# Since 'database' is inside 'backend', we import it like this:
from backend.database.connection import SessionLocal
from backend.database.models import StocksMaster

# URL for Angel One's daily master list
INSTRUMENT_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
TOKEN_MAP_FILE = os.path.join(os.path.dirname(__file__), "token_map.json")


def update_token_map():
    print("⏳ Downloading Angel One OpenAPIScripMaster.json (this takes a moment)...")
    try:
        response = requests.get(INSTRUMENT_URL)
        data = response.json()

        # 1. Get all symbols from DB
        db = SessionLocal()
        my_stocks = db.query(StocksMaster.symbol).all()
        db.close()

        my_symbols = {stock[0] for stock in my_stocks}

        if not my_symbols:
            print("⚠️ Database is empty! No stocks to map. Upload stocks via Dashboard first.")
            return

        print(f"📋 Found {len(my_symbols)} stocks in database to map...")

        # 2. Filter Angel List
        relevant_tokens = {}
        for item in data:
            name = item.get("name")
            exch_seg = item.get("exch_seg")
            symbol = item.get("symbol")

            if name in my_symbols and exch_seg == "NSE" and symbol.endswith("-EQ"):
                relevant_tokens[name] = item.get("token")

        # 3. Save Map
        with open(TOKEN_MAP_FILE, "w") as f:
            json.dump(relevant_tokens, f)

        print(f"✅ Token Map updated! Mapped {len(relevant_tokens)} stocks.")
        print(f"📂 Saved to {TOKEN_MAP_FILE}")

    except Exception as e:
        print(f"❌ Error updating token map: {e}")


if __name__ == "__main__":
    update_token_map()