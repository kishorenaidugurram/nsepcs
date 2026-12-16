#!/usr/bin/env python3
"""
Demonstration stock scanner with synthetic data for testing Telegram integration
Run with actual network access to use real data
"""

import os
from datetime import datetime
import requests
import numpy as np
import pandas as pd

# Configuration
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID')
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage" if TELEGRAM_BOT_TOKEN else None

# Demo stocks
DEMO_STOCKS = [
    {'symbol': 'RELIANCE', 'price': 2850.50, 'rsi': 62.5, 'adx': 28.3, 'volume_ratio': 1.8, 'strength': 78, 'confidence': 'HIGH'},
    {'symbol': 'TCS', 'price': 4320.75, 'rsi': 55.2, 'adx': 25.1, 'volume_ratio': 2.1, 'strength': 72, 'confidence': 'HIGH'},
    {'symbol': 'HDFCBANK', 'price': 1680.25, 'rsi': 58.9, 'adx': 26.5, 'volume_ratio': 1.9, 'strength': 70, 'confidence': 'MEDIUM'},
    {'symbol': 'INFY', 'price': 2250.60, 'rsi': 51.3, 'adx': 22.8, 'volume_ratio': 1.6, 'strength': 68, 'confidence': 'MEDIUM'},
    {'symbol': 'ICICIBANK', 'price': 955.50, 'rsi': 60.1, 'adx': 27.2, 'volume_ratio': 2.3, 'strength': 75, 'confidence': 'HIGH'},
    {'symbol': 'SBIN', 'price': 580.25, 'rsi': 54.7, 'adx': 24.5, 'volume_ratio': 1.7, 'strength': 67, 'confidence': 'MEDIUM'},
]


def send_telegram_message(message: str, parse_mode: str = "HTML") -> bool:
    """Send message to Telegram"""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print(f"⚠️  Telegram credentials not configured.")
        print(f"Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables to send messages.")
        print(f"\nMessage that would be sent:")
        print(message)
        return False

    try:
        payload = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': message,
            'parse_mode': parse_mode
        }
        response = requests.post(TELEGRAM_API_URL, data=payload, timeout=10)

        if response.status_code == 200:
            print(f"✅ Message sent to Telegram successfully")
            return True
        else:
            print(f"❌ Failed to send: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False


def format_stock_result(stock: dict) -> str:
    """Format stock for Telegram"""
    confidence_emoji = "🟢" if stock['confidence'] == "HIGH" else "🟡"

    return f"""
<b>{stock['symbol']}</b> {confidence_emoji}
Price: ₹{stock['price']:.2f}
Pattern: Bullish Momentum
Strength: {stock['strength']:.0f}% | RSI: {stock['rsi']:.1f} | ADX: {stock['adx']:.1f}
Volume: {stock['volume_ratio']:.2f}x avg
━━━━━━━━━━━━━━━━━━━━━━
"""


def format_telegram_report(stocks: list) -> str:
    """Format full report for Telegram"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    message = f"""
<b>📈 NSE F&O PCS SCANNER REPORT</b>
<b>Time:</b> {timestamp}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>🎯 FILTER CRITERIA:</b>
• Min Strength: 65%
• Min Confidence: MEDIUM
• RSI Range: 40-75
• Min ADX: 20
• Min Volume: 1.5x

<b>✅ RESULTS: {len(stocks)} Stocks Found</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

    for stock in stocks[:10]:
        message += format_stock_result(stock)

    if len(stocks) > 10:
        message += f"\n📊 <b>... and {len(stocks) - 10} more stocks</b>\n"

    message += """━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️ <i>Disclaimer: For educational purposes. Not financial advice.</i>"""

    return message


def main():
    """Main execution"""
    print("=" * 60)
    print("NSE F&O PCS Scanner - DEMO MODE")
    print("=" * 60)
    print(f"\n📊 Demo Results ({len(DEMO_STOCKS)} stocks found):\n")

    for stock in DEMO_STOCKS:
        print(f"  {stock['symbol']:12} Strength: {stock['strength']:3.0f}% RSI: {stock['rsi']:5.1f} ADX: {stock['adx']:5.1f}")

    # Format and send report
    message = format_telegram_report(DEMO_STOCKS)

    print(f"\n📱 Preparing Telegram message...")
    send_telegram_message(message)

    print("\n✅ Scan complete!")


if __name__ == "__main__":
    main()
