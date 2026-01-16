from datetime import datetime

from sqlalchemy import Column, Integer, String, DECIMAL, TIMESTAMP, ForeignKey, func, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql.sqltypes import Float, DateTime

Base = declarative_base()

# --- YOUR ORIGINAL TABLES ---

class StocksMaster(Base):
    __tablename__ = 'stocks_master'

    symbol = Column(String(20), primary_key=True)

    company_name = Column(String(100))
    token = Column(String(20), nullable=True)
    current_price = Column(DECIMAL(10, 2), nullable=False)
    dma_200 = Column(DECIMAL(10, 2))
    pe_ratio = Column(DECIMAL(10, 2))
    pledged_percentage = Column(DECIMAL(5, 2))
    market_cap = Column(DECIMAL(15, 2))
    prev_close = Column(DECIMAL(10, 2))
    today_open = Column(DECIMAL(10, 2))
    last_updated = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

class ShortlistedUniverse(Base):
    __tablename__ = 'shortlisted_universe'

    symbol = Column(String(20), ForeignKey('stocks_master.symbol'), primary_key=True)
    added_at = Column(TIMESTAMP, server_default=func.now())
    closing_price = Column(DECIMAL(10, 2), nullable=True)  # <--- Added
    reason = Column(String(255), nullable=True)

class PriceLogs(Base):
    __tablename__ = 'price_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('stocks_master.symbol'))
    price = Column(DECIMAL(10, 2), nullable=False)
    timestamp = Column(TIMESTAMP, server_default=func.now())

# --- NEW TABLES FOR PORTFOLIO AND ALERTS ---

class AlertLogs(Base):
    __tablename__ = 'alert_logs'
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(50))
    alert_type = Column(String(50))     # "OPEN_GAP" or "INTRADAY_DROP"
    percent_drop = Column(Float)
    window_minutes = Column(Integer)    # 0 for Gap, 60/120 for Intraday
    reference_price = Column(Float)     # Prev Close or Price 1hr ago
    current_price = Column(Float)
    timestamp = Column(DateTime, default=datetime.now)
    message = Column(String(255))

class Portfolio(Base):
    """Tracks your active positions and money management"""
    __tablename__ = 'portfolio'

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('stocks_master.symbol'))
    buy_price = Column(DECIMAL(10, 2), nullable=False)
    quantity = Column(Integer, nullable=False)
    entry_timestamp = Column(TIMESTAMP, server_default=func.now())
    status = Column(String(20), default='OPEN') # 'OPEN' or 'CLOSED'
    alert_id = Column(Integer, ForeignKey('alert_logs.id')) # Link to the signal that triggered this buy