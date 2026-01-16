# 🦅 Eagle Eye: Algorithmic Trading Alert System

**Eagle Eye** is a production-grade, real-time market surveillance engine designed to detect intraday momentum crashes and volatility spikes across a custom watchlist.

Unlike traditional indicators that rely on candle closes, Eagle Eye uses a **Rolling Window Algorithm** to calculate Rate of Change (ROC) on a minute-by-minute basis, eliminating blind spots and delivering sub-second alerts.

---

## 🚀 Key Features

* **🧠 Intelligent Rolling Window:** Continuously scans a user-defined timeframe (e.g., last 20 mins) for price drops, catching moves that fixed-timeframe charts miss.
* **🛡️ Failover Architecture:** Features a robust "Hybrid Engine" that automatically switches data ingestion from **Angel One SmartAPI** (Primary) to **Yahoo Finance** (Backup) if the broker connection lags or fails.
* **❄️ Smart Cooldown:** Implements a state-machine based suppression logic to prevent alert fatigue, ensuring you receive only unique, actionable signals.
* **📊 Live Command Center:** A Streamlit-based dashboard for real-time monitoring of active stocks, alert logs, and system health status.
* **⚡ Zero-Lag Monitoring:** Powered by Python's efficient polling mechanism to handle 50+ stocks concurrently without performance degradation.

---

## 🛠️ Tech Stack

* **Backend:** Python 3.10+, FastAPI (Architecture)
* **Frontend:** Streamlit
* **Database:** SQLite (via SQLAlchemy ORM)
* **APIs:** Angel One SmartAPI, Yahoo Finance (`yfinance`), Telegram Bot API
* **Async/Tasks:** Threaded Polling Mechanism

---

## ⚙️ Installation & Setup

1.  **Clone the Repository**
    ```bash
    git clone [https://github.com/yourusername/eagle-eye-trading.git](https://github.com/yourusername/eagle-eye-trading.git)
    cd eagle-eye-trading
    ```

2.  **Create Virtual Environment**
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Mac/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment Variables**
    Create a `.env` file in the root directory and add your credentials:
    ```ini
    ANGEL_API_KEY=your_api_key
    ANGEL_CLIENT_CODE=your_client_code
    ANGEL_PIN=your_pin
    ANGEL_TOTP_KEY=your_totp_key
    TELEGRAM_BOT_TOKEN=your_bot_token
    TELEGRAM_CHAT_ID=your_chat_id
    ```

5.  **Run the System**
    ```bash
    python run_all.py
    ```

---

## 📸 How It Works

1.  **Universe Management:** Upload a CSV of stocks to the dashboard. The system instantly maps them to their trading tokens.
2.  **Strategy Config:** Set your **Drop Threshold** (e.g., 3%) and **Lookback Window** (e.g., 20 mins).
3.  **Monitor:** The bot polls live data every minute. If `(Current Price - Old Price) < -3%`, it triggers an alert.
4.  **Alert:** You receive an instant notification on Telegram with the stock name and drop percentage.

---

## ⚠️ Disclaimer
*This software is for educational purposes only. Algorithmic trading involves significant risk. The developers are not responsible for any financial losses incurred while using this system.*

---

**Developed by Harshal Khilari** ```

---

### **Step 3: Generate `requirements.txt`**
Before you push, you need to tell GitHub what libraries your project uses.
Open your terminal (make sure your `venv` is active) and run:

```bash
pip freeze > requirements.txt