import sys
import os
import uvicorn
import io
import pandas as pd
import requests
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List

# --- PATH SETUP ---
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# --- IMPORTS ---
from backend.database import models
from backend.database.connection import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)
app = FastAPI(title="Agentic Trading Backend")


# --- DEPENDENCIES ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_angel_token_map():
    url = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
    try:
        print("⏳ Fetching Angel One Token Map...")
        data = requests.get(url).json()
        token_map = {}
        for item in data:
            if item['exch_seg'] == 'NSE' and item['symbol'].endswith('-EQ'):
                clean_sym = item['symbol'].replace('-EQ', '').strip()
                token_map[clean_sym] = item['token']
        print(f"✅ Loaded {len(token_map)} tokens.")
        return token_map
    except Exception as e:
        print(f"❌ Failed to fetch tokens: {e}")
        return {}


# --- ENDPOINTS ---
@app.get("/")
def home():
    return {"message": "✅ Trading Agent Backend is Running!"}


@app.post("/universe/upload")
async def upload_universe(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV.")

    try:
        # 1. READ FILE
        contents = await file.read()
        df = pd.read_csv(io.StringIO(contents.decode('utf-8')))
        df.columns = [c.lower().strip() for c in df.columns]

        if 'symbol' not in df.columns:
            raise HTTPException(status_code=400, detail="CSV must have a 'Symbol' column.")

        # 2. FETCH TOKENS
        token_map = get_angel_token_map()

        # 3. PREPARE DATA LISTS
        symbols_to_process = []
        for _, row in df.iterrows():
            sym = str(row['symbol']).upper().strip()
            if len(sym) > 0 and sym != "NAN":
                symbols_to_process.append(sym)

        print(f"\n📥 Processing {len(symbols_to_process)} symbols...")

        # --- STEP A: UPSERT MASTER TABLE (PARENT) ---
        # We ensure EVERY stock exists in Master before touching Shortlist
        for sym in symbols_to_process:
            token = token_map.get(sym)

            # Check if exists
            master_stock = db.query(models.StocksMaster).filter(models.StocksMaster.symbol == sym).first()

            if not master_stock:
                # Create New
                new_stock = models.StocksMaster(symbol=sym, token=token, current_price=0.0)
                db.add(new_stock)
            else:
                # Update Token if missing
                if token and not master_stock.token:
                    master_stock.token = token

        # 🔥 CRITICAL COMMIT 1: Save Parents First!
        db.commit()

        # --- STEP B: UPSERT SHORTLIST TABLE (CHILD) ---
        count = 0
        for sym in symbols_to_process:
            # Now we are 100% sure 'sym' exists in Master, so ForeignKey won't fail
            shortlist_entry = models.ShortlistedUniverse(symbol=sym)
            db.merge(shortlist_entry)  # Merge handles "Insert if new, Do nothing if exists"
            count += 1

        # 🔥 CRITICAL COMMIT 2: Save Children
        db.commit()

        print(f"✅ Success! Processed {count} stocks.")
        return {
            "status": "success",
            "message": f"Successfully processed {count} stocks.",
            "count": count
        }

    except Exception as e:
        db.rollback()  # Undo changes if error
        print(f"❌ Database Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)