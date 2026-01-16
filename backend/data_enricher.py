import yfinance as yf


def get_stock_fundamentals(symbol):
    """
    Fetches Market Cap and PE Ratio from Yahoo Finance.
    Returns default values if data is missing.
    """
    try:
        # Yahoo Finance needs '.NS' for NSE stocks (e.g., RELIANCE.NS)
        ticker_symbol = f"{symbol}.NS"
        stock = yf.Ticker(ticker_symbol)

        # .info dictionary contains all the juicy details
        info = stock.info

        # Extract data safely (defaults to 0 if missing)
        market_cap = info.get('marketCap', 0)
        pe_ratio = info.get('trailingPE', 0)

        # Convert Market Cap to Crores (Yahoo gives bytes/absolute numbers)
        # 1 Crore = 10,000,000
        market_cap_cr = round(market_cap / 10000000, 2)

        return {
            "market_cap": market_cap_cr,
            "pe_ratio": round(pe_ratio, 2)
        }

    except Exception as e:
        # print(f"⚠️ Could not fetch data for {symbol}: {e}")
        return {"market_cap": 0, "pe_ratio": 0}


# --- TEST IT ---
if __name__ == "__main__":
    print("Fetching info for COALINDIA...")
    data = get_stock_fundamentals("COALINDIA")
    print(data)