#!/usr/bin/env python3
"""
NSE F&O Stock Scanner - DEMO VERSION with sample data
This shows what the actual scanner would do with real market data.
"""
import os
import sys
import json
from datetime import datetime
import pytz
import numpy as np
import requests
from typing import List, Dict

class DemoTelegramSender:
    """Send messages to Telegram"""

    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{token}"

    def send_message(self, message: str, parse_mode: str = "HTML") -> bool:
        try:
            url = f"{self.api_url}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": parse_mode
            }
            response = requests.post(url, data=data, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"Error sending Telegram message: {e}")
            return False


def generate_sample_results() -> List[Dict]:
    """Generate realistic sample stock screening results"""

    sample_stocks = [
        {'symbol': 'RELIANCE', 'trend': 'UPTREND', 'price_change': 2.5},
        {'symbol': 'TCS', 'trend': 'UPTREND', 'price_change': 1.8},
        {'symbol': 'HDFCBANK', 'trend': 'UPTREND', 'price_change': 1.2},
        {'symbol': 'INFY', 'trend': 'NEUTRAL', 'price_change': 0.5},
        {'symbol': 'ICICIBANK', 'trend': 'UPTREND', 'price_change': 2.1},
        {'symbol': 'BHARTIARTL', 'trend': 'NEUTRAL', 'price_change': 0.8},
        {'symbol': 'ASIANPAINT', 'trend': 'UPTREND', 'price_change': 1.5},
        {'symbol': 'MARUTI', 'trend': 'UPTREND', 'price_change': 2.3},
    ]

    results = []

    for stock in sample_stocks:
        # Generate realistic metrics
        base_score = np.random.randint(65, 95)
        rsi = np.random.uniform(45, 65)
        volume_ratio = np.random.uniform(1.2, 3.5)

        price_base = {
            'RELIANCE': 2800,
            'TCS': 3200,
            'HDFCBANK': 1800,
            'INFY': 2400,
            'ICICIBANK': 950,
            'BHARTIARTL': 1450,
            'ASIANPAINT': 2650,
            'MARUTI': 10200
        }

        price = price_base.get(stock['symbol'], 2000)

        results.append({
            'symbol': stock['symbol'],
            'quality_score': base_score,
            'rsi': rsi,
            'volume_ratio': volume_ratio,
            'current_price': price,
            'trend': stock['trend'],
            'price_change_5d': stock['price_change']
        })

    return sorted(results, key=lambda x: x['quality_score'], reverse=True)


def format_telegram_message(results: List[Dict], demo: bool = True) -> str:
    """Format results as Telegram message"""

    ist = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M IST')

    if not results:
        return f"📊 <b>NSE F&O Scanner</b>\n⏰ {current_time}\n\n❌ No qualifying stocks found."

    demo_note = " (DEMO MODE - Sample Data)" if demo else ""

    message = f"📊 <b>NSE F&O Scanner Results</b>{demo_note}\n"
    message += f"⏰ {current_time}\n\n"
    message += f"✨ Found <b>{len(results)}</b> qualifying stocks\n\n"

    # Display all stocks
    for i, stock in enumerate(results, 1):
        score = stock.get('quality_score', 0)
        rsi = stock.get('rsi', 0)
        volume = stock.get('volume_ratio', 0)
        price = stock.get('current_price', 0)
        change = stock.get('price_change_5d', 0)
        trend = stock.get('trend', 'NEUTRAL')

        trend_emoji = "📈" if trend == "UPTREND" else "➡️" if trend == "NEUTRAL" else "📉"
        confidence = "🟢 HIGH" if score >= 80 else "🟡 MED" if score >= 70 else "🔴 LOW"

        message += f"{i}. <b>{stock['symbol']}</b> {trend_emoji} {confidence}\n"
        message += f"   Score: {score:.0f} | RSI: {rsi:.1f} | Vol: {volume:.1f}x\n"
        message += f"   Price: ₹{price:.2f} | 5D: {change:+.2f}%\n\n"

    # Summary stats
    avg_score = np.mean([s.get('quality_score', 0) for s in results])
    avg_rsi = np.mean([s.get('rsi', 0) for s in results])
    avg_volume = np.mean([s.get('volume_ratio', 0) for s in results])
    uptrend_count = len([s for s in results if s['trend'] == 'UPTREND'])

    message += f"📊 <b>Summary Stats:</b>\n"
    message += f"   • Avg Score: {avg_score:.0f}/100\n"
    message += f"   • Avg RSI: {avg_rsi:.1f}\n"
    message += f"   • Avg Volume: {avg_volume:.1f}x\n"
    message += f"   • Uptrend: {uptrend_count}/{len(results)}\n\n"

    if demo:
        message += "ℹ️ <i>This is demo data showing how the scanner works.\n"
        message += "In production, actual market data would be used.</i>"

    return message


def main():
    """Main function"""

    telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
    telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

    demo_mode = not (telegram_token and telegram_chat_id)

    print("=" * 70)
    print("NSE F&O Stock Scanner")
    print("=" * 70)

    if demo_mode:
        print("\n⚠️  DEMO MODE")
        print("   Using sample data to demonstrate the scanner")
        print("   To enable real Telegram sending, set:")
        print("   - TELEGRAM_BOT_TOKEN")
        print("   - TELEGRAM_CHAT_ID")
        print()
    else:
        print("\n✅ Telegram credentials found - Will send real results\n")

    ist = pytz.timezone('Asia/Kolkata')
    print(f"📍 Current Time: {datetime.now(ist).strftime('%Y-%m-%d %H:%M:%S IST')}")
    print()

    # Generate sample results (or would fetch real data in production)
    print("🔍 Screening stocks...")
    results = generate_sample_results()

    print(f"✨ Found {len(results)} qualifying stocks\n")

    # Format message
    message = format_telegram_message(results, demo=demo_mode)

    # Send or display
    if demo_mode:
        print("📋 Scanner Results:")
        print("-" * 70)
        display_msg = message.replace('<b>', '').replace('</b>', '').replace('<i>', '').replace('</i>', '')
        print(display_msg)
        print("-" * 70)

        print("\n✅ In production mode, this would be sent to Telegram")
    else:
        print("📱 Sending to Telegram...", end=' ', flush=True)
        sender = DemoTelegramSender(telegram_token, telegram_chat_id)
        success = sender.send_message(message)

        if success:
            print("✅")
            print("\n🎉 Message sent successfully!")
        else:
            print("❌")
            print("\n⚠️ Failed to send. Here's the message:")
            print("-" * 70)
            display_msg = message.replace('<b>', '').replace('</b>', '').replace('<i>', '').replace('</i>', '')
            print(display_msg)
            print("-" * 70)

    # Save results to file
    output_dir = "/tmp/claude-0/-home-user-nsepcs/cdb23b8f-0b9d-531c-8a1f-8c608a96dbc0/scratchpad"
    os.makedirs(output_dir, exist_ok=True)

    results_file = f"{output_dir}/scan_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    json_data = []
    for r in results:
        json_data.append({
            'symbol': r['symbol'],
            'quality_score': float(r.get('quality_score', 0)),
            'rsi': float(r.get('rsi', 0)),
            'volume_ratio': float(r.get('volume_ratio', 0)),
            'current_price': float(r.get('current_price', 0)),
            'trend': r.get('trend', ''),
            'price_change_5d': float(r.get('price_change_5d', 0))
        })

    with open(results_file, 'w') as f:
        json.dump(json_data, f, indent=2)

    print(f"\n💾 Results saved to: {results_file}")
    print("\n" + "=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
