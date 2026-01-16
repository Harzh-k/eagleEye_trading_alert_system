import time
import os
import sys
import json
from datetime import datetime

# --- PATH SETUP (Same as monitor) ---
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

# Import the Bot Class
from backend.intraday_monitor import HybridMonitor

# Define File Paths
LIVE_STATUS_FILE = os.path.join(parent_dir, 'backend', 'live_status.json')


def run_simulation():
    print("\n🧪 STARTING SIMULATION MODE")
    print("-------------------------")

    # 1. Initialize the Bot (without connecting to Angel One)
    bot = HybridMonitor()
    print("✅ Bot Initialized (Offline Mode)")

    # 2. Inject Fake Data
    # We simulate 3 stocks: One Normal, One Warning, One CRASH
    print("\n📝 Injecting Fake Market Data...")

    fake_tokens = {
        '111': {'symbol': 'RELIANCE-TEST', 'high': 2500.0, 'curr': 2490.0},  # Normal
        '222': {'symbol': 'TATA-WARNING', 'high': 1000.0, 'curr': 965.0},  # 3.5% Drop
        '333': {'symbol': 'ADANI-CRASH', 'high': 3000.0, 'curr': 2750.0}  # 8.3% Drop (Should Trigger Alert)
    }

    bot.stock_state = {}

    for token, data in fake_tokens.items():
        bot.stock_state[token] = {
            'symbol': data['symbol'],
            'high': data['high'],
            'curr': data['curr'],
            'drop': 0.0  # Will be calculated by check_alert
        }

    # 3. Trigger the Logic
    print("⚙️ Processing Logic...")
    for token in fake_tokens:
        bot.check_alert(token)

    # 4. Update the Dashboard File manually (since the loop isn't running)
    print("💾 Updating Dashboard File...")
    export_data = []
    for t, d in bot.stock_state.items():
        status = "Normal"
        if d['drop'] > 7:
            status = "🔥 CRITICAL"
        elif d['drop'] > 5:
            status = "🚨 MAJOR"
        elif d['drop'] > 3:
            status = "⚠️ WARNING"

        export_data.append({
            "symbol": d['symbol'],
            "price": d['curr'],
            "high": d['high'],
            "drop": d['drop'],
            "status": status
        })

    with open(LIVE_STATUS_FILE, "w") as f:
        json.dump(export_data, f)

    print("\n✅ Simulation Complete!")
    print("👉 Check your Telegram App now.")
    print("👉 Check Dashboard Tab 4 (It should show ADANI-CRASH in Red).")


if __name__ == "__main__":
    run_simulation()