from datetime import datetime, timedelta
from sqlalchemy import func
from backend.database.models import PriceLogs, StocksMaster


def check_for_alerts(db, symbol):
    alerts = []
    stock = db.query(StocksMaster).filter_by(symbol=symbol).first()

    # --- SCENARIO A: OPEN GAP ALERT ---
    # Trigger if today's open dropped 7-10% from yesterday's close
    if stock.prev_close > 0:
        gap_drop = (stock.prev_close - stock.today_open) / stock.prev_close * 100
        if gap_drop >= 7:
            alerts.append(f"🚨 OPEN GAP: {symbol} opened {gap_drop:.2f}% lower!")

    # --- SCENARIO B: INTRADAY DROP (1h and 2h Windows) ---
    windows = [60, 120]  # Minutes
    for minutes in windows:
        time_threshold = datetime.now() - timedelta(minutes=minutes)

        # Get the highest price in this window
        max_price = db.query(func.max(PriceLogs.price)).filter(
            PriceLogs.symbol == symbol,
            PriceLogs.timestamp >= time_threshold
        ).scalar()

        if max_price:
            intraday_drop = (max_price - stock.current_price) / max_price * 100
            if intraday_drop >= 7:
                alerts.append(f"⚠️ DROP ALERT: {symbol} fell {intraday_drop:.2f}% in the last {minutes} mins!")

    return alerts