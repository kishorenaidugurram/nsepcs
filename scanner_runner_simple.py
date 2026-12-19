#!/usr/bin/env python3
"""
NSE F&O PCS Scanner - Simplified version without ta package
"""

import sys
import json
from datetime import datetime
import pandas as pd
import numpy as np
import yfinance as yf
import pytz
import requests
import os
import warnings
warnings.filterwarnings('ignore')

IST = pytz.timezone('Asia/Kolkata')

# Top 25 F&O Stocks
F_AND_O_STOCKS = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS',
    'BHARTIARTL.NS', 'ITC.NS', 'SBIN.NS', 'LT.NS', 'KOTAKBANK.NS',
    'AXISBANK.NS', 'MARUTI.NS', 'ASIANPAINT.NS', 'WIPRO.NS', 'ONGC.NS',
    'NTPC.NS', 'POWERGRID.NS', 'TATAMOTORS.NS', 'TECHM.NS', 'ULTRACEMCO.NS',
    'SUNPHARMA.NS', 'TITAN.NS', 'COALINDIA.NS', 'BAJFINANCE.NS', 'HCLTECH.NS'
]

class SimpleScanner:
    @staticmethod
    def calculate_rsi(prices, period=14):
        """Calculate RSI"""
        deltas = np.diff(prices)
        seed = deltas[:period+1]
        up = seed[seed >= 0].sum() / period
        down = -seed[seed < 0].sum() / period
        rs = up / down if down != 0 else 0
        rsi = np.zeros_like(prices, dtype=float)
        rsi[:period] = 100.0 - 100.0 / (1.0 + rs)

        for i in range(period, len(prices)):
            delta = deltas[i-1]
            if delta > 0:
                upval = delta
                downval = 0.0
            else:
                upval = 0.0
                downval = -delta

            up = (up * (period - 1) + upval) / period
            down = (down * (period - 1) + downval) / period
            rs = up / down if down != 0 else 0
            rsi[i] = 100.0 - 100.0 / (1.0 + rs)

        return rsi

    @staticmethod
    def calculate_macd(prices, fast=12, slow=26, signal=9):
        """Calculate MACD"""
        ema_fast = pd.Series(prices).ewm(span=fast).mean().values
        ema_slow = pd.Series(prices).ewm(span=slow).mean().values
        macd = ema_fast - ema_slow
        macd_signal = pd.Series(macd).ewm(span=signal).mean().values
        histogram = macd - macd_signal
        return macd, macd_signal, histogram

    @staticmethod
    def fetch_and_analyze(symbol):
        """Fetch stock data and analyze"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="3mo", interval="1d")

            if len(data) < 20:
                return None

            prices = data['Close'].values

            # Calculate indicators
            rsi = SimpleScanner.calculate_rsi(prices)
            sma_20 = pd.Series(prices).rolling(window=20).mean().values
            sma_50 = pd.Series(prices).rolling(window=50).mean().values

            macd, macd_signal, _ = SimpleScanner.calculate_macd(prices)

            current_price = prices[-1]
            current_rsi = rsi[-1]
            current_sma_20 = sma_20[-1]
            current_sma_50 = sma_50[-1]
            current_macd = macd[-1]
            current_macd_signal = macd_signal[-1]

            # Simple ADX approximation using ATR volatility
            highs = data['High'].values
            lows = data['Low'].values
            tr = np.maximum(highs - lows, np.abs(highs - prices[:-1]), np.abs(lows - prices[:-1]))
            atr = pd.Series(tr).rolling(window=14).mean().values[-1]

            current_volume = data['Volume'].values[-1]
            avg_volume_20 = data['Volume'].tail(20).mean()
            volume_ratio = current_volume / avg_volume_20 if avg_volume_20 > 0 else 0

            # Apply basic filters
            rsi_valid = 40 <= current_rsi <= 75
            adx_valid = atr > 0  # Basic volatility check
            ma_support = current_price > current_sma_20 * 0.98

            if not (rsi_valid and adx_valid and ma_support):
                return None

            # Calculate strength score
            rsi_score = ((current_rsi - 40) / 35) * 30 if current_rsi >= 40 else 0
            ma_score = 20 if current_price > current_sma_20 else 10
            macd_score = 20 if current_macd > current_macd_signal else 10
            volume_score = 15 if volume_ratio >= 1.0 else 5

            strength = min(100, rsi_score + ma_score + macd_score + volume_score)

            if strength < 60:  # Minimum strength threshold
                return None

            return {
                'symbol': symbol,
                'price': float(current_price),
                'rsi': float(current_rsi),
                'strength': float(strength),
                'volume_ratio': float(volume_ratio),
                'sma_20': float(current_sma_20),
                'above_ma': bool(current_price > current_sma_20),
                'macd_positive': bool(current_macd > current_macd_signal)
            }

        except Exception as e:
            print(f"  ✗ Error: {str(e)[:50]}")
            return None

def send_to_telegram(results):
    """Send results to Telegram"""
    telegram_bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

    if not telegram_bot_token or not telegram_chat_id:
        return False

    try:
        message = format_telegram_message(results)
        url = f"https://api.telegram.org/bot{telegram_bot_token}/sendMessage"
        payload = {'chat_id': telegram_chat_id, 'text': message, 'parse_mode': 'HTML'}

        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200

    except Exception as e:
        print(f"Telegram error: {str(e)}")
        return False

def format_telegram_message(results):
    """Format results as Telegram message"""
    if not results:
        return "🔍 <b>NSE PCS Scanner</b>\n\n❌ No stocks found.\nTimestamp: " + datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")

    message = f"🔍 <b>NSE PCS Scanner Results</b>\n📊 Found {len(results)} stocks\n\n<b>Top Matches:</b>\n"

    for idx, stock in enumerate(results[:10], 1):
        symbol_clean = stock['symbol'].replace('.NS', '')
        message += f"\n{idx}. <b>{symbol_clean}</b>\n   ₹{stock['price']:.2f} | Strength: {stock['strength']:.0f}% | RSI: {stock['rsi']:.0f}"

    if len(results) > 10:
        message += f"\n\n... and {len(results) - 10} more"

    message += "\n\n🕐 " + datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    return message

def save_results(results):
    """Save results to Excel and CSV"""
    if not results:
        print("No results to save.")
        return

    df = pd.DataFrame(results)
    df = df[['symbol', 'price', 'strength', 'rsi', 'volume_ratio', 'sma_20', 'above_ma']]
    df.columns = ['Stock', 'Price', 'Strength%', 'RSI', 'VolRatio', 'SMA20', 'AboveMA']

    output_file = '/home/user/nsepcs/scan_results.xlsx'

    try:
        df.to_excel(output_file, index=False)
        print(f"✓ Results saved: {output_file}")
        return output_file
    except Exception as e:
        print(f"Save error: {str(e)}")
        return None

def main():
    print("=" * 70)
    print("NSE F&O PCS SCANNER - AUTOMATED RUNNER")
    print("=" * 70)
    print(f"Started: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S IST')}\n")

    print("Scanning 25 F&O stocks...")
    print("-" * 70)

    results = []
    for idx, symbol in enumerate(F_AND_O_STOCKS, 1):
        print(f"[{idx:2d}/25] {symbol:15s} ", end="", flush=True)
        analysis = SimpleScanner.fetch_and_analyze(symbol)

        if analysis:
            results.append(analysis)
            print(f"✓ MATCH (Strength: {analysis['strength']:.0f}%)")
        else:
            print("✗")

    # Sort by strength
    results.sort(key=lambda x: x['strength'], reverse=True)

    print("\n" + "=" * 70)
    print("RESULTS SUMMARY")
    print("=" * 70)

    if results:
        print(f"\n✓ Found {len(results)} qualifying stocks:\n")
        for idx, stock in enumerate(results, 1):
            print(f"{idx:2d}. {stock['symbol']:15s} ₹{stock['price']:10.2f} | "
                  f"Strength: {stock['strength']:6.1f}% | RSI: {stock['rsi']:6.1f}")
    else:
        print("\n✗ No stocks found matching criteria")

    # Save results
    print("\n" + "-" * 70)
    save_results(results)

    # Send to Telegram
    print("\nAttempting Telegram notification...", end=" ")
    if send_to_telegram(results):
        print("✓ Sent to Telegram")
    else:
        telegram_bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        if not telegram_bot_token or not telegram_chat_id:
            print("⚠️  No Telegram credentials configured")
            print("   Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables")
        else:
            print("✗ Failed to send to Telegram")

    print("\n" + "=" * 70)
    print("SCAN COMPLETED")
    print("=" * 70)

    return 0 if results else 1

if __name__ == "__main__":
    sys.exit(main())
