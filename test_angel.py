import os
import requests
from dotenv import load_dotenv

load_dotenv()

def send_test_signal():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    message = "🚀 *Trading Agent Active*\nReady to monitor 7-10% intraday drops."

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}

    response = requests.post(url, data=payload)
    if response.status_code == 200:
        print("✅ Alert sent to your phone!")
    else:
        print(f"❌ Failed: {response.text}")

if __name__ == "__main__":
    send_test_signal()