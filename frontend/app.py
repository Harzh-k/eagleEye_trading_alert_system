import sys
import os
import time
import json
import pandas as pd
import requests
import streamlit as st
from datetime import datetime, timedelta
from sqlalchemy import text, desc

# 1. PAGE CONFIG
st.set_page_config(
    page_title="Eagle Eye Algo",
    page_icon="🦅",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. PATH SETUP
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

# 3. DATABASE IMPORTS
from backend.database.connection import SessionLocal
from backend.database.models import StocksMaster, ShortlistedUniverse, PriceLogs, AlertLogs

# 4. CUSTOM CSS
st.markdown("""
    <style>
        header {visibility: hidden;}
        div[data-testid="stMetricValue"] {
            font-size: 28px;
            font-weight: bold;
            color: #00C853;
        }
        div.stContainer {
            padding: 1rem;
            border-radius: 10px;
            border: 1px solid #e0e0e0;
        }
        .stButton>button {
            border-radius: 8px;
        }
    </style>
""", unsafe_allow_html=True)

# 5. HEADER
c1, c2 = st.columns([3, 1])
with c1:
    st.title("🦅 Eagle Eye Trading System")
    st.caption("Automated Hybrid Momentum Scanner & Alert Engine")
with c2:
    st.markdown("### 🟢 System Online")

# =========================================================
# TABS
# =========================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "🏠 Home",
    "🗂️ Universe Manager",
    "⚙️ Strategy Config",
    "🔴 Live Command Center"
])

# =========================================================
# TAB 1: HOME DASHBOARD
# =========================================================
with tab1:
    st.markdown("### 📊 System Overview")
    session = SessionLocal()
    try:
        total_stocks = session.query(ShortlistedUniverse).count()
        total_alerts = session.query(AlertLogs).count()
        last_alert = session.query(AlertLogs).order_by(AlertLogs.timestamp.desc()).first()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Active Stocks", total_stocks, border=True)
        col2.metric("Total Alerts Triggered", total_alerts, border=True)

        if last_alert:
            time_ago = (datetime.now() - last_alert.timestamp).total_seconds() / 60
            col3.metric("Last Alert", f"{int(time_ago)} mins ago", border=True)
        else:
            col3.metric("Last Alert", "None", border=True)
        col4.metric("Engine Status", "Running", border=True)

        st.divider()
        st.info("👈 Select a Tab to manage stocks, configure rules, or monitor live markets.")
    finally:
        session.close()

# =========================================================
# TAB 2: UNIVERSE MANAGER (Fixed Label Warning)
# =========================================================
with tab2:
    st.header("🗂️ Manage Trading Universe")

    col_left, col_right = st.columns([1, 2], gap="large")

    # --- LEFT: ADD STOCKS ---
    with col_left:
        with st.container():
            st.subheader("➕ Add Stocks")
            add_mode = st.radio("Input Method:", ["📂 Upload CSV", "✍️ Manual Entry"], horizontal=True)

            # METHOD A: CSV UPLOAD (API Based)
            if "Upload CSV" in add_mode:
                st.info("Upload CSV from Screener.in. Must have a **'Symbol'** column.")

                # 🔥 FIX IS HERE: Added label and label_visibility
                uploaded_file = st.file_uploader(
                    "Upload CSV File",
                    type=["csv"],
                    label_visibility="collapsed"
                )

                if uploaded_file:
                    if st.button("🚀 Process File", type="primary", width='stretch'):
                        with st.spinner("⏳ Sending to Engine (Mapping Tokens)..."):
                            try:
                                # CALL BACKEND API
                                files = {"file": (uploaded_file.name, uploaded_file, "text/csv")}
                                response = requests.post("http://localhost:8000/universe/upload", files=files)

                                if response.status_code == 200:
                                    data = response.json()
                                    st.success(f"✅ {data['message']}")
                                    time.sleep(1)
                                    st.rerun()
                                else:
                                    st.error(f"❌ Server Error: {response.text}")
                            except Exception as e:
                                st.error(f"❌ Connection Error: Is the backend running? {e}")

            # METHOD B: MANUAL ENTRY
            else:
                st.caption("Enter symbols (e.g., `RELIANCE, INFY`)")
                manual_text = st.text_area("Enter Symbols", height=100, label_visibility="collapsed")
                if st.button("✨ Add Manual", width='stretch'):
                    if manual_text:
                        symbols = [s.strip().upper() for s in manual_text.split(",") if s.strip()]
                        session = SessionLocal()
                        count = 0
                        for s in symbols:
                            if len(s) > 0:
                                if not session.query(StocksMaster).filter_by(symbol=s).first():
                                    session.add(StocksMaster(symbol=s))
                                session.merge(ShortlistedUniverse(symbol=s))
                                count += 1
                        session.commit()
                        session.close()
                        st.success(f"Added {count} stocks manually.")
                        time.sleep(1)
                        st.rerun()

    # --- RIGHT: DELETE & VIEW ---
    with col_right:
        with st.container():
            st.subheader("🗑️ Manage Watchlist")

            session = SessionLocal()
            # This query returns a PAIR: (ShortlistedUniverse Object, Token String)
            universe = session.query(ShortlistedUniverse, StocksMaster.token) \
                .outerjoin(StocksMaster, ShortlistedUniverse.symbol == StocksMaster.symbol) \
                .order_by(ShortlistedUniverse.added_at.desc()).all()
            session.close()

            if universe:
                # 🔥 FIX 1: Access the first item of the tuple [u[0].symbol]
                stock_list = [u[0].symbol for u in universe]

                view_data = []
                for item in universe:
                    u, token = item[0], item[1]  # Unpack the pair
                    status = "✅ Ready" if token else "⚠️ No Token"
                    view_data.append({
                        "Symbol": u.symbol,
                        "Status": status,
                        "Added": u.added_at.strftime('%d-%b %H:%M')
                    })

                selected = st.multiselect("Select to Delete:", stock_list, placeholder="Search symbol...")

                if selected:
                    if st.button(f"🗑️ DELETE {len(selected)} STOCKS", type="primary"):
                        session = SessionLocal()
                        session.query(ShortlistedUniverse).filter(ShortlistedUniverse.symbol.in_(selected)).delete(
                            synchronize_session=False)
                        session.commit()
                        session.close()
                        st.success("Deleted!")
                        st.rerun()

                st.markdown("---")
                st.markdown(f"**📋 Watchlist Status ({len(universe)})**")
                st.dataframe(pd.DataFrame(view_data), width='stretch', hide_index=True)
            else:
                st.warning("Watchlist is empty.")

# =========================================================
# TAB 3: STRATEGY CONFIGURATION (Clean & Smart)
# =========================================================
with tab3:
    st.header("⚙️ Strategy Configuration")

    with st.container():
        st.subheader("🧠 Algo Rules")
        st.caption("Configure logic for Day Crashes & Sniper Momentum Drops.")

        config_path = "bot_config.json"
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
        except:
            config = {"drop_threshold": 3.0, "lookback_minutes": 20, "sound": True}

        with st.form("hybrid_config"):
            c1, c2, c3 = st.columns(3)

            # 1. THRESHOLD
            drop_pct = c1.number_input(
                "📉 Alert Threshold (%)",
                min_value=0.5,
                value=float(config.get("drop_threshold", 3.0)),
                step=0.5,
                help="Trigger alert if price drops by this %."
            )

            # 2. LOOKBACK (The Window)
            lookback = c2.number_input(
                "⏳ Sniper Lookback (Mins)",
                min_value=5,
                value=int(config.get("lookback_minutes", 20)),
                step=5,
                help="Compare Current Price vs Price X mins ago. (Auto-Cooldown applies)"
            )

            # 3. SOUND
            sound = c3.checkbox("🔊 Sound Alerts", value=config.get("sound", True))

            st.markdown("<br>", unsafe_allow_html=True)
            if st.form_submit_button("💾 Save Settings", use_container_width=True):
                new_conf = {
                    "drop_threshold": drop_pct,
                    "lookback_minutes": lookback,
                    "sound": sound
                }
                with open(config_path, "w") as f:
                    json.dump(new_conf, f, indent=4)
                st.success(f"✅ Rules Updated! Sniper Window: {lookback} minutes")
                time.sleep(1)
                st.rerun()

# =========================================================
# TAB 4: LIVE COMMAND CENTER (With Time Context)
# =========================================================
with tab4:
    st.header("🔴 Live Command Center")

    # Load Config
    config_path = "bot_config.json"
    try:
        with open(config_path, "r") as f:
            config = json.load(f)
    except:
        config = {"lookback_minutes": 20}
    LOOKBACK = int(config.get("lookback_minutes", 20))

    # Controls
    c1, c2 = st.columns([4, 1])
    with c1:
        st.info(f"✅ ENGINE ACTIVE | Watching for Day Drops & {LOOKBACK}-Min Sniper Drops")
    with c2:
        auto_refresh = st.toggle("⚡ Auto-Refresh", value=True)

    session = SessionLocal()
    try:
        # A. ALERTS SECTION (Unchanged)
        c_alert_1, c_alert_2 = st.columns([5, 1])
        with c_alert_1:
            st.subheader("🚨 Signal History")
        with c_alert_2:
            if st.button("🗑️ Clear Log", type="primary", help="Delete all past alerts"):
                session.query(AlertLogs).delete()
                session.commit()
                st.success("History Cleared!")
                time.sleep(1)
                st.rerun()

        alerts = session.query(AlertLogs).order_by(AlertLogs.timestamp.desc()).all()

        if alerts:
            alert_data = []
            for a in alerts:
                icon = "📉" if a.alert_type == "OPEN_GAP" else "⚡"
                alert_data.append({
                    "Time": a.timestamp.strftime('%H:%M:%S'),
                    "Symbol": f"{icon} {a.symbol}",
                    "Type": "Day Crash" if a.alert_type == "OPEN_GAP" else "Sniper Drop",
                    "Drop %": f"🔻 {a.percent_drop:.2f}%",
                    "Price Then": f"₹{a.reference_price}",
                    "Price Now": f"₹{a.current_price}",
                    "Message": a.message
                })
            st.dataframe(pd.DataFrame(alert_data), width='stretch', hide_index=True)
        else:
            st.info("🛡️ No alerts detected yet.")

        st.divider()

        # B. WATCHLIST SECTION (Updated with Time)
        st.subheader(f"📺 Live Market")

        test = session.execute(text("SELECT 1")).scalar()
        if test:
            last_log = session.query(PriceLogs).order_by(PriceLogs.timestamp.desc()).first()

            if last_log:
                now = datetime.now()
                lag = (now - last_log.timestamp).total_seconds()

                # 1. SCOPE BANNER (Calculate the exact window times)
                window_start = (now - timedelta(minutes=LOOKBACK)).strftime('%H:%M')
                window_end = now.strftime('%H:%M')

                # Show Status + Scope
                m1, m2 = st.columns([1, 2])
                if lag > 300:
                    m1.warning(f"⏸️ MARKET OFFLINE (Last update: {int(lag / 60)}m ago)")
                else:
                    m1.success(f"🟢 DATA LIVE ({int(lag)}s lag)")

                # Display the "From - To" logic visually
                m2.info(f"🔎 Sniper Scope: **{window_start}** ➔ **{window_end}** (Last {LOOKBACK} min)")

                shortlist = session.query(ShortlistedUniverse).all()

                if shortlist:
                    watchlist_data = []
                    target_time = now - timedelta(minutes=LOOKBACK)

                    for s in shortlist:
                        p = session.query(PriceLogs).filter(PriceLogs.symbol == s.symbol).order_by(
                            PriceLogs.timestamp.desc()).first()

                        price = 0.0
                        update_time = "--:--:--"
                        day_change_str = "⚪ 0.00%"
                        sniper_str = "⚪ 0.00%"
                        prev_close = 0.0

                        if p:
                            price = p.price
                            # 🔥 NEW: Update Time Column
                            update_time = p.timestamp.strftime('%H:%M:%S')
                            prev_close = s.closing_price if s.closing_price else 0.0

                            is_today = p.timestamp.date() == datetime.now().date()

                            if is_today:
                                # Day Change
                                if prev_close > 0:
                                    day_pct = ((price - prev_close) / prev_close) * 100
                                    icon = "🔴" if day_pct < 0 else "🟢"
                                    day_change_str = f"{icon} {day_pct:+.2f}%"

                                # Sniper Change
                                old_p = session.query(PriceLogs).filter(PriceLogs.symbol == s.symbol).filter(
                                    PriceLogs.timestamp <= target_time).order_by(desc(PriceLogs.timestamp)).first()
                                if old_p and old_p.price > 0:
                                    sniper_pct = ((price - old_p.price) / old_p.price) * 100
                                    icon = "🔻" if sniper_pct < 0 else "🔹"
                                    sniper_str = f"{icon} {sniper_pct:+.2f}%"

                        watchlist_data.append({
                            "Symbol": s.symbol,
                            "Time": update_time,  # <--- Added Time Column here
                            "Price": f"₹{price}",
                            "Day Change": day_change_str,
                            f"Sniper ({LOOKBACK}m)": sniper_str,
                            "Prev Close": f"₹{prev_close}"
                        })

                    # Show dataframe with new column order
                    st.dataframe(
                        pd.DataFrame(watchlist_data),
                        width='stretch',
                        hide_index=True,
                        column_config={"Time": st.column_config.TextColumn("🕒 Last Update")}  # Pretty Header
                    )
                else:
                    st.warning("Watchlist empty. Go to Tab 2 to add stocks.")
            else:
                st.warning("Waiting for data stream...")
    except Exception as e:
        st.error(f"View Error: {e}")
    finally:
        session.close()

    if auto_refresh:
        time.sleep(2)
        st.rerun()