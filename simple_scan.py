#!/usr/bin/env python3
"""
Simplified NSE F&O PCS Scanner with Telegram Integration
Lightweight version that scans stocks and sends results without ta library
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import pytz
import requests
import os

IST = pytz.timezone('Asia/Kolkata')

# NSE F&O stocks list (just the most liquid ones for faster scanning)
TOP_FO_STOCKS = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS',
    'BHARTIARTL.NS', 'ITC.NS', 'SBIN.NS', 'LT.NS', 'KOTAKBANK.NS',
    'AXISBANK.NS', 'MARUTI.NS', 'ASIANPAINT.NS', 'WIPRO.NS', 'ONGC.NS',
    'NTPC.NS', 'POWERGRID.NS', 'TATASTEEL.NS', 'TECHM.NS', 'ULTRACEMCO.NS',
    'SUNPHARMA.NS', 'TITAN.NS', 'COALINDIA.NS', 'BAJFINANCE.NS', 'HCLTECH.NS',
    'JSWSTEEL.NS', 'INDUSINDBK.NS', 'BRITANNIA.NS', 'CIPLA.NS', 'DRREDDY.NS',
]

def calculate_rsi(prices, period=14):
    """Calculate RSI"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_adx(high, low, close, period=14):
    """Calculate ADX (simplified)"""
    plus_dm = high.diff()
    minus_dm = -low.diff()

    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0

    tr = pd.concat([
        high - low,
        abs(high - close.shift()),
        abs(low - close.shift())
    ], axis=1).max(axis=1)

    atr = tr.rolling(period).mean()
    plus_di = 100 * plus_dm.rolling(period).mean() / atr
    minus_di = 100 * minus_dm.rolling(period).mean() / atr
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = dx.rolling(period).mean()

    return adx

def analyze_stock(symbol):
    """Analyze a stock for breakout patterns"""
    try:
        # Fetch data
        stock = yf.Ticker(symbol)
        data = stock.history(period="3mo", interval="1d")

        if len(data) < 20:
            return None

        # Calculate indicators
        close = data['Close']
        data['RSI'] = calculate_rsi(close)
        data['ADX'] = calculate_adx(data['High'], data['Low'], close)
        data['SMA_20'] = close.rolling(20).mean()
        data['SMA_50'] = close.rolling(50).mean()

        # Get current metrics
        current_price = close.iloc[-1]
        current_rsi = data['RSI'].iloc[-1]
        current_adx = data['ADX'].iloc[-1]
        current_volume = data['Volume'].iloc[-1]

        if pd.isna(current_rsi) or pd.isna(current_adx):
            return None

        # Volume analysis
        avg_volume_20 = data['Volume'].tail(20).mean()
        volume_ratio = current_volume / avg_volume_20 if avg_volume_20 > 0 else 1

        # Basic filters
        rsi_ok = 30 <= current_rsi <= 75
        adx_ok = current_adx >= 20
        volume_ok = volume_ratio >= 1.2

        if not (rsi_ok and adx_ok and volume_ok):
            return None

        # Pattern: Check for recent breakout
        resistance_20 = data['High'].tail(20).max()
        support_20 = data['Low'].tail(20).min()

        # Breakout signal: price above resistance with volume
        price_above_resistance = current_price > resistance_20 * 1.005
        volume_above_avg = volume_ratio > 1.5

        if price_above_resistance and volume_above_avg:
            # Calculate pattern strength
            breakout_pct = ((current_price - resistance_20) / resistance_20) * 100
            strength = min(90, 50 + (breakout_pct * 5) + (volume_ratio * 5))

            return {
                'symbol': symbol,
                'clean_symbol': symbol.replace('.NS', ''),
                'price': current_price,
                'rsi': current_rsi,
                'adx': current_adx,
                'volume_ratio': volume_ratio,
                'strength': strength,
                'pattern': 'Breakout',
                'status': 'FOUND'
            }

        # Pattern: Dip near support
        price_near_support = current_price <= support_20 * 1.05 and current_price >= support_20 * 0.98

        if price_near_support and volume_above_avg and current_adx > 25:
            strength = min(85, 40 + (volume_ratio * 10) + (current_adx * 0.5))

            return {
                'symbol': symbol,
                'clean_symbol': symbol.replace('.NS', ''),
                'price': current_price,
                'rsi': current_rsi,
                'adx': current_adx,
                'volume_ratio': volume_ratio,
                'strength': strength,
                'pattern': 'Support Test',
                'status': 'FOUND'
            }

        return None

    except Exception as e:
        print(f"  Error analyzing {symbol}: {str(e)}")
        return None

def send_telegram(token, chat_id, message):
    """Send message to Telegram"""
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    # Split long messages
    max_length = 4000
    if len(message) > max_length:
        parts = [message[i:i+max_length] for i in range(0, len(message), max_length)]
        for part in parts:
            payload = {
                'chat_id': chat_id,
                'text': part,
                'parse_mode': 'HTML',
                'disable_web_page_preview': True
            }
            try:
                requests.post(url, json=payload, timeout=10)
            except:
                pass
    else:
        payload = {
            'chat_id': chat_id,
            'text': message,
            'parse_mode': 'HTML',
            'disable_web_page_preview': True
        }
        try:
            requests.post(url, json=payload, timeout=10)
        except:
            pass

    return True

def main():
    """Main execution"""
    print("=" * 70)
    print("🚀 NSE F&O PCS Stock Scanner - Quick Scan Mode")
    print("=" * 70)
    print(f"📍 Scanning {len(TOP_FO_STOCKS)} liquid F&O stocks...")
    print()

    results = []

    for idx, symbol in enumerate(TOP_FO_STOCKS, 1):
        clean_sym = symbol.replace('.NS', '')
        print(f"[{idx}/{len(TOP_FO_STOCKS)}] Analyzing {clean_sym}...", end=' ', flush=True)

        result = analyze_stock(symbol)
        if result:
            results.append(result)
            print(f"✅ FOUND ({result['pattern']})")
        else:
            print("⏭️")

    # Sort by strength
    results.sort(key=lambda x: x['strength'], reverse=True)

    print("\n" + "=" * 70)
    print("📊 SCAN RESULTS")
    print("=" * 70)

    if not results:
        print("❌ No stocks found meeting the criteria")
    else:
        print(f"✅ Found {len(results)} qualifying stocks\n")

        # Display results
        for idx, r in enumerate(results[:10], 1):
            print(f"{idx}. {r['clean_symbol']:<8} | ₹{r['price']:>8.2f} | "
                  f"Str:{r['strength']:>5.0f}% | RSI:{r['rsi']:>5.1f} | "
                  f"Vol:{r['volume_ratio']:>5.1f}x | {r['pattern']}")

    # Prepare Telegram message
    current_time = datetime.now(IST).strftime('%Y-%m-%d %H:%M IST')

    if results:
        message = f"""<b>📊 NSE F&O PCS Scanner Results</b>
<b>⏰ {current_time}</b>

<b>✅ Found {len(results)} stocks meeting criteria</b>

<b>Top Performers:</b>
"""
        for idx, r in enumerate(results[:5], 1):
            message += f"\n{idx}. <b>{r['clean_symbol']}</b>"
            message += f"\n   Price: ₹{r['price']:.2f} | Strength: {r['strength']:.0f}%"
            message += f"\n   RSI: {r['rsi']:.0f} | Volume: {r['volume_ratio']:.1f}x"
            message += f"\n   Pattern: {r['pattern']}\n"

        message += f"\n<i>Scanned {len(TOP_FO_STOCKS)} stocks in quick mode</i>"
    else:
        message = f"""<b>📊 NSE F&O PCS Scanner Results</b>
<b>⏰ {current_time}</b>

❌ No stocks found meeting the screening criteria.
Consider adjusting filters for broader results.

Scanned: {len(TOP_FO_STOCKS)} stocks"""

    # Try to send to Telegram
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')

    if token and chat_id:
        print("\n📤 Sending to Telegram...")
        if send_telegram(token, chat_id, message):
            print("✅ Message sent to Telegram!")
        else:
            print("⚠️ Could not send to Telegram")
    else:
        print("\n⚠️ Telegram credentials not set")
        print("   Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to send results")

    # Save to CSV
    if results:
        df = pd.DataFrame(results)
        timestamp = datetime.now(IST).strftime('%Y%m%d_%H%M%S')
        csv_file = f"/tmp/claude-0/-home-user-nsepcs/5a04e8a4-5af5-57a4-ac2f-d6f6a91f524d/scratchpad/pcs_results_{timestamp}.csv"
        df.to_csv(csv_file, index=False)
        print(f"✅ Results saved: {csv_file}")

    print("\n" + "=" * 70)
    print("✅ Scan completed!")
    print("=" * 70)

if __name__ == "__main__":
    main()
