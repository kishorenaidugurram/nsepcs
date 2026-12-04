#!/usr/bin/env python3
"""
PCS Scanner with Telegram Integration
Simplified runner that sends filtered stocks to Telegram
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import warnings
warnings.filterwarnings('ignore')

try:
    import yfinance as yf
    import pandas_ta as ta
except ImportError as e:
    print(f"Warning: {e}")
    print("Installing required packages...")
    os.system("pip install -q yfinance pandas-ta")
    import yfinance as yf
    import pandas_ta as ta

def send_to_telegram(message, telegram_token=None, telegram_chat_id=None):
    """Send message to Telegram"""
    if not telegram_token or not telegram_chat_id:
        telegram_token = os.environ.get('TELEGRAM_BOT_TOKEN')
        telegram_chat_id = os.environ.get('TELEGRAM_CHAT_ID')

    if not telegram_token or not telegram_chat_id:
        print("\n⚠️  Telegram credentials not configured:")
        print(f"   TELEGRAM_BOT_TOKEN: {'✓' if telegram_token else '✗ NOT SET'}")
        print(f"   TELEGRAM_CHAT_ID: {'✓' if telegram_chat_id else '✗ NOT SET'}")
        print("\nTo enable Telegram notifications, set environment variables:")
        print('  export TELEGRAM_BOT_TOKEN="your_bot_token_here"')
        print('  export TELEGRAM_CHAT_ID="your_chat_id_here"')
        return False

    url = f"https://api.telegram.org/bot{telegram_token}/sendMessage"
    payload = {
        'chat_id': telegram_chat_id,
        'text': message,
        'parse_mode': 'HTML'
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("✅ Message sent to Telegram successfully")
            return True
        else:
            print(f"❌ Telegram API error: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Failed to send to Telegram: {e}")
        return False

def calculate_rsi(data, period=14):
    """Calculate RSI"""
    if len(data) < period:
        return 50
    close = data['Close'].values
    delta = np.diff(close)
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)

    avg_gain = np.mean(gain[-period:])
    avg_loss = np.mean(loss[-period:])

    if avg_loss == 0:
        return 100 if avg_gain > 0 else 50

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def analyze_stock(symbol, period="3mo"):
    """Analyze a single stock and return metrics"""
    try:
        # Download data
        ticker = f"{symbol}.NS" if not symbol.startswith('^') else symbol
        data = yf.download(ticker, period=period, progress=False, threads=False)

        if data is None or len(data) == 0:
            return None

        # Calculate indicators
        rsi = calculate_rsi(data)

        # Volume ratio (today vs average)
        avg_volume = data['Volume'].iloc[-20:].mean()
        today_volume = data['Volume'].iloc[-1]
        volume_ratio = today_volume / avg_volume if avg_volume > 0 else 1

        # Price action
        close_price = data['Close'].iloc[-1]

        # Simple PCS suitability score based on RSI and volume
        # For PCS, we want bullish setups with good volume
        rsi_score = max(0, min(100, (100 - abs(rsi - 50)) * 2))  # Sweet spot: RSI 40-60
        volume_score = min(100, volume_ratio * 50)  # Higher volume is better
        price_momentum = ((data['Close'].iloc[-1] - data['Close'].iloc[-5]) / data['Close'].iloc[-5]) * 100 if len(data) >= 5 else 0
        momentum_score = max(0, min(100, 50 + price_momentum * 2))

        # Combined PCS suitability (0-100)
        pcs_suitability = (rsi_score * 0.4 + volume_score * 0.3 + momentum_score * 0.3)

        # Pattern strength (simplified - based on recent price action)
        recent_high = data['High'].iloc[-20:].max()
        recent_low = data['Low'].iloc[-20:].min()
        range_pct = ((recent_high - recent_low) / recent_low * 100) if recent_low > 0 else 0
        strength = max(0, min(100, 50 + range_pct * 5))  # Volatility indicates pattern strength

        return {
            'symbol': symbol,
            'current_price': close_price,
            'rsi': rsi,
            'volume_ratio': volume_ratio,
            'pcs_suitability': pcs_suitability,
            'strength': strength,
            'momentum': price_momentum,
            'data': data
        }
    except Exception as e:
        print(f"   Error analyzing {symbol}: {e}")
        return None

def run_pcs_scan(min_pcs_suitability=70, min_strength=65, limit=15):
    """Run PCS scan on stocks"""

    # Stock universe
    stocks = [
        # Tier 1
        'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'SBIN', 'LT', 'ITC',
        # Tier 2
        'KOTAKBANK', 'AXISBANK', 'HCLTECH', 'WIPRO', 'MARUTI', 'ASIANPAINT',
        'BHARTIARTL', 'SUNPHARMA', 'TATAMOTORS', 'ADANIENT',
        # Tier 3
        'BAJFINANCE', 'BAJAJFINSV', 'INDUSINDBK', 'TECHM', 'TITAN', 'NESTLEIND',
        'ULTRACEMCO', 'POWERGRID', 'NTPC', 'ONGC', 'COALINDIA', 'JSWSTEEL',
        'TATASTEEL', 'HINDALCO'
    ]

    print(f"\n{'='*70}")
    print(f"🚀 PCS SCANNER ANALYSIS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}")
    print(f"📊 Scanning {len(stocks)} stocks (Min PCS: {min_pcs_suitability}%, Min Strength: {min_strength}%)")
    print()

    results = []

    for idx, symbol in enumerate(stocks, 1):
        print(f"\r   [{idx:2d}/{len(stocks)}] Analyzing {symbol:12s}...", end='', flush=True)
        stock_data = analyze_stock(symbol)

        if stock_data and stock_data['pcs_suitability'] >= min_pcs_suitability:
            results.append(stock_data)

    print("\r" + " "*60 + "\r", end='')

    # Sort by PCS suitability
    results.sort(key=lambda x: x['pcs_suitability'], reverse=True)
    results = results[:limit]

    return results

def format_telegram_message(results):
    """Format results for Telegram"""
    if not results:
        return """<b>🎯 PCS SCANNER RESULTS</b>
<i>No stocks met the filter criteria today</i>
<code>Min PCS Fit: 70% | Generated: {}</code>""".format(datetime.now().strftime('%H:%M UTC'))

    timestamp = datetime.now().strftime('%d %b %Y %H:%M UTC')

    message = f"""<b>🎯 PCS SCANNER RESULTS</b>
<i>{timestamp}</i>

"""

    for idx, stock in enumerate(results, 1):
        confidence = "🟢 HIGH" if stock['pcs_suitability'] >= 80 else "🟡 MED" if stock['pcs_suitability'] >= 70 else "🔴 LOW"
        message += f"""<b>{idx}. {stock['symbol']}</b>
📊 PCS: {stock['pcs_suitability']:.0f}% | Strength: {stock['strength']:.0f}%
💰 Price: ₹{stock['current_price']:.2f} | RSI: {stock['rsi']:.0f}
📈 Momentum: {stock['momentum']:+.2f}% | Vol: {stock['volume_ratio']:.1f}x
{confidence}

"""

    message += f"<code>Total: {len(results)} stocks | Filter: PCS ≥70%</code>"
    return message

def main():
    """Main execution"""

    # Get configuration from environment or use defaults
    min_pcs = int(os.environ.get('MIN_PCS_SUITABILITY', '70'))
    min_strength = int(os.environ.get('MIN_STRENGTH', '65'))
    max_stocks = int(os.environ.get('MAX_STOCKS', '15'))

    print(f"\n📋 Configuration:")
    print(f"   Min PCS Suitability: {min_pcs}%")
    print(f"   Min Strength: {min_strength}%")
    print(f"   Max Results: {max_stocks}")

    # Run analysis
    results = run_pcs_scan(
        min_pcs_suitability=min_pcs,
        min_strength=min_strength,
        limit=max_stocks
    )

    # Display results
    print(f"\n{'='*70}")
    if results:
        print(f"✅ Found {len(results)} stocks with PCS suitability ≥ {min_pcs}%:\n")
        for idx, stock in enumerate(results, 1):
            conf = "HIGH" if stock['pcs_suitability'] >= 80 else "MEDIUM" if stock['pcs_suitability'] >= 70 else "LOW"
            print(f"{idx:2d}. {stock['symbol']:12s} | PCS: {stock['pcs_suitability']:5.0f}% | "
                  f"Strength: {stock['strength']:5.0f}% | Price: ₹{stock['current_price']:8.2f} | {conf}")
    else:
        print("⚠️  No stocks met the filter criteria")

    # Format message for Telegram
    message = format_telegram_message(results)

    # Display preview
    print(f"\n{'='*70}")
    print("📤 Telegram Message Preview:")
    print("-" * 70)
    preview = message.replace('<b>', '').replace('</b>', '').replace('<i>', '').replace('</i>', '').replace('<code>', '').replace('</code>', '')
    print(preview)
    print("-" * 70)

    # Send to Telegram
    send_to_telegram(message)

    print(f"{'='*70}\n")

    # Also save to file
    output_file = '/tmp/pcs_scanner_results.json'
    with open(output_file, 'w') as f:
        json.dump([{k: v for k, v in s.items() if k != 'data'} for s in results], f, indent=2, default=str)
    print(f"💾 Results saved to: {output_file}")

if __name__ == "__main__":
    main()
