from sqlalchemy.orm import Session
from backend.database.models import StocksMaster, ShortlistedUniverse


def run_fundamental_screener(db: Session):
    """
    Scans stocks_master and updates shortlisted_universe based on PDF logic.
    """
    # 1. Fetch all stocks from the master table
    all_stocks = db.query(StocksMaster).all()
    newly_shortlisted = []

    for stock in all_stocks:
        # Avoid division by zero
        if stock.current_price <= 0:
            continue

        dma_ratio = stock.dma_200 / stock.current_price

        # Scenario 1 (Source: 178-182)
        s1 = (dma_ratio >= 1.11 and 0 < stock.pe_ratio < 50 and
              stock.pledged_percentage == 0 and stock.market_cap > 200)

        # Scenario 2 (Source: 184-187)
        s2 = (dma_ratio > 1.1 and stock.pe_ratio < 50 and
              stock.pledged_percentage == 0 and 200 < stock.market_cap < 500000)

        if s1 or s2:
            newly_shortlisted.append(stock.symbol)

    # 2. Update the Shortlisted table
    # Clear old shortlist and add new one
    db.query(ShortlistedUniverse).delete()
    for symbol in newly_shortlisted:
        db.add(ShortlistedUniverse(symbol=symbol))

    db.commit()
    return newly_shortlisted