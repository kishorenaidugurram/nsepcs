#!/usr/bin/env python3
"""
Standalone NSE F&O Scanner with Telegram Integration
Finds stocks meeting technical criteria and sends to Telegram
"""

import os
import sys
import json
from datetime import datetime
import pytz
import pandas as pd
import numpy as np
import yfinance as yf
import requests
import warnings

warnings.filterwarnings('ignore')

# Telegram configuration
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID')

# NSE F&O stocks (top 50 for quick scan)
STOCKS_TO_SCAN = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS',
    'BHARTIARTL.NS', 'ITC.NS', 'SBIN.NS', 'LT.NS', 'KOTAKBANK.NS',
    'AXISBANK.NS', 'MARUTI.NS', 'ASIANPAINT.NS', 'WIPRO.NS', 'ONGC.NS',
    'NTPC.NS', 'POWERGRID.NS', 'TATASTEEL.NS', 'TECHM.NS', 'ULTRACEMCO.NS',
    'SUNPHARMA.NS', 'TITAN.NS', 'COALINDIA.NS', 'BAJFINANCE.NS', 'HCLTECH.NS',
    'JSWSTEEL.NS', 'INDUSINDBK.NS', 'BRITANNIA.NS', 'CIPLA.NS', 'DRREDDY.NS',
    'EICHERMOT.NS', 'GRASIM.NS', 'HEROMOTOCO.NS', 'HINDALCO.NS', 'BPCL.NS',
    'M&M.NS', 'BAJAJ-AUTO.NS', 'SHRIRAMFIN.NS', 'ADANIPORTS.NS', 'APOLLOHOSP.NS',
    'BAJAJFINSV.NS', 'DIVISLAB.NS', 'NESTLEIND.NS', 'TRENT.NS', 'HDFCLIFE.NS',
    'SBILIFE.NS', 'LTIM.NS', 'ADANIENT.NS', 'HINDUNILVR.NS', 'FORTIS.NS'
]

def calculate_rsi(data, period=14):
    """Calculate RSI"""
    delta = data['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_sma(data, period):
    """Calculate Simple Moving Average"""
    return data['Close'].rolling(window=period).mean()

def fetch_stock_data(symbol, period='3mo'):
    """Fetch stock data from Yahoo Finance"""
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period=period, interval='1d')
        return data if len(data) >= 20 else None
    except:
        return None

def analyze_stock(symbol):
    """Analyze a single stock"""
    try:
        # Fetch data
        data = fetch_stock_data(symbol)
        if data is None or len(data) < 20:
            return None

        # Calculate indicators
        data['RSI'] = calculate_rsi(data)
        data['SMA_20'] = calculate_sma(data, 20)
        data['SMA_50'] = calculate_sma(data, 50)

        # Get current values
        current_price = data['Close'].iloc[-1]
        current_rsi = data['RSI'].iloc[-1]
        current_sma_20 = data['SMA_20'].iloc[-1]
        current_sma_50 = data['SMA_50'].iloc[-1]
        current_volume = data['Volume'].iloc[-1]
        avg_volume_20 = data['Volume'].tail(20).mean()

        # Calculate volume ratio
        volume_ratio = current_volume / avg_volume_20 if avg_volume_20 > 0 else 0

        # Basic filtering criteria
        criteria_met = 0
        signals = []

        # Criterion 1: RSI in healthy range (40-70)
        if 40 <= current_rsi <= 70:
            criteria_met += 1
            signals.append(f"✓ RSI {current_rsi:.0f} (healthy)")

        # Criterion 2: Price above SMA 20 and 50
        if current_price > current_sma_20 and current_sma_20 > current_sma_50:
            criteria_met += 1
            signals.append("✓ Above key MAs (bullish trend)")

        # Criterion 3: Volume spike
        if volume_ratio >= 1.5:
            criteria_met += 1
            signals.append(f"✓ Volume spike ({volume_ratio:.1f}x avg)")

        # Criterion 4: Price close to recent high (breakout potential)
        recent_high = data['High'].tail(20).max()
        distance_to_high = ((recent_high - current_price) / current_price) * 100
        if distance_to_high <= 3:
            criteria_met += 1
            signals.append(f"✓ Near recent high ({distance_to_high:.1f}% away)")

        # Calculate score (0-100)
        score = (criteria_met / 4) * 100

        if score >= 50:  # At least 2 criteria met
            return {
                'symbol': symbol,
                'clean_symbol': symbol.replace('.NS', ''),
                'price': current_price,
                'rsi': current_rsi,
                'sma_20': current_sma_20,
                'sma_50': current_sma_50,
                'volume_ratio': volume_ratio,
                'score': score,
                'signals': signals,
                'criteria_met': criteria_met
            }

        return None

    except Exception as e:
        print(f"  ❌ Error: {str(e)[:40]}")
        return None

def send_telegram_message(message):
    """Send message to Telegram"""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("\n⚠️  Telegram credentials not set:")
        print("   Set environment variables: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID")
        return False

    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': message,
            'parse_mode': 'HTML',
            'disable_web_page_preview': True
        }
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("✅ Telegram message sent!")
            return True
        else:
            print(f"❌ Telegram error: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Telegram send error: {str(e)}")
        return False

def format_telegram_message(results):
    """Format results for Telegram"""
    if not results:
        message = "🔍 <b>NSE F&O Stock Scanner</b>\n\n"
        message += "⏱️ <i>No stocks meeting criteria found today</i>"
        return message

    ist = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M IST')

    message = f"🔍 <b>NSE F&O Stock Scanner</b>\n"
    message += f"<i>{current_time}</i>\n\n"
    message += f"📊 Found <b>{len(results)}</b> qualifying stocks:\n\n"

    for i, result in enumerate(results[:15], 1):
        symbol = result['clean_symbol']
        price = result['price']
        rsi = result['rsi']
        score = result['score']
        volume = result['volume_ratio']
        criteria = result['criteria_met']

        message += f"<b>{i}. {symbol}</b>\n"
        message += f"   💰 ₹{price:.2f} | 📈 RSI: {rsi:.0f} | Vol: {volume:.1f}x\n"
        message += f"   🎯 Score: {score:.0f}% | {criteria}/4 criteria\n\n"

    if len(results) > 15:
        message += f"<i>... and {len(results) - 15} more stocks</i>\n"

    return message

def main():
    """Main execution"""
    print("=" * 60)
    print("NSE F&O Stock Scanner")
    print("=" * 60)
    print()

    ist = pytz.timezone('Asia/Kolkata')
    print(f"📅 Date: {datetime.now(ist).strftime('%Y-%m-%d %H:%M IST')}")
    print(f"📊 Scanning: {len(STOCKS_TO_SCAN)} stocks\n")

    results = []

    for i, symbol in enumerate(STOCKS_TO_SCAN, 1):
        print(f"[{i:2d}/{len(STOCKS_TO_SCAN)}] {symbol:15s}", end=' ', flush=True)

        result = analyze_stock(symbol)
        if result:
            results.append(result)
            print(f"✅ Found (Score: {result['score']:.0f}%)")
        else:
            print("❌")

    print()
    print("=" * 60)

    # Sort by score
    results.sort(key=lambda x: x['score'], reverse=True)

    # Format message
    message = format_telegram_message(results)

    print(f"\n🎯 Results: {len(results)} stocks found\n")

    # Print to console
    print(message.replace('<b>', '').replace('</b>', '').replace('<i>', '').replace('</i>', ''))

    # Send via Telegram
    print("\n📱 Sending to Telegram...")
    send_telegram_message(message)

    # Save results to file
    if results:
        output_file = f"/tmp/scan_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w') as f:
            json.dump([{k: v for k, v in r.items() if k != 'signals'} for r in results], f, indent=2)
        print(f"💾 Results saved to: {output_file}")

if __name__ == "__main__":
    main()
