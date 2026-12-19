#!/usr/bin/env python3
"""
NSE F&O PCS Scanner Runner - Standalone script to run scanner and send to Telegram
Designed to run as a scheduled task
"""

import sys
import os
import json
from datetime import datetime
import pandas as pd
import numpy as np
import yfinance as yf
import ta
import pytz
import requests
from io import BytesIO
import warnings
warnings.filterwarnings('ignore')

# Configuration
IST = pytz.timezone('Asia/Kolkata')

# Default filter configuration
DEFAULT_FILTERS = {
    'rsi_min': 40,
    'rsi_max': 75,
    'adx_min': 15,
    'ma_support': True,
    'ma_type': 'SMA',
    'ma_tolerance': 2.0,
    'pattern_strength_min': 60,
    'volume_breakout_ratio': 1.5,
    'lookback_days': 20,
    'enable_daily_analysis': True,
    'enable_weekly_validation': True,
    'pattern_filters': {
        'current_day_breakout': True,
        'cup_and_handle': True,
        'flat_base': True,
        'bump_and_run': True,
        'rectangle_bottom': True,
        'double_bottom': True,
        'head_and_shoulders': True
    }
}

# F&O Stocks to scan
F_AND_O_STOCKS = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS',
    'BHARTIARTL.NS', 'ITC.NS', 'SBIN.NS', 'LT.NS', 'KOTAKBANK.NS',
    'AXISBANK.NS', 'MARUTI.NS', 'ASIANPAINT.NS', 'WIPRO.NS', 'ONGC.NS',
    'NTPC.NS', 'POWERGRID.NS', 'TATAMOTORS.NS', 'TECHM.NS', 'ULTRACEMCO.NS',
    'SUNPHARMA.NS', 'TITAN.NS', 'COALINDIA.NS', 'BAJFINANCE.NS', 'HCLTECH.NS'
]

class StockScanner:
    def __init__(self):
        self.ist = IST

    def fetch_stock_data(self, symbol, period="3mo"):
        """Fetch and calculate technical indicators for a stock"""
        try:
            stock = yf.Ticker(symbol)
            data = stock.history(period=period, interval="1d")

            if len(data) < 20:
                return None

            # Calculate technical indicators
            data['RSI'] = ta.momentum.RSIIndicator(data['Close']).rsi()
            data['SMA_20'] = ta.trend.SMAIndicator(data['Close'], window=20).sma_indicator()
            data['SMA_50'] = ta.trend.SMAIndicator(data['Close'], window=50).sma_indicator()
            data['EMA_20'] = ta.trend.EMAIndicator(data['Close'], window=20).ema_indicator()
            data['MACD'] = ta.trend.MACD(data['Close']).macd()
            data['MACD_signal'] = ta.trend.MACD(data['Close']).macd_signal()
            data['ADX'] = ta.trend.ADXIndicator(data['High'], data['Low'], data['Close']).adx()
            data['ATR'] = ta.volatility.AverageTrueRange(data['High'], data['Low'], data['Close']).average_true_range()

            return data
        except Exception as e:
            print(f"Error fetching {symbol}: {str(e)}")
            return None

    def analyze_stock(self, symbol, data, filters):
        """Analyze a stock and check if it meets filter criteria"""
        try:
            if data is None or len(data) < 20:
                return None

            current_price = data['Close'].iloc[-1]
            current_rsi = data['RSI'].iloc[-1]
            current_adx = data['ADX'].iloc[-1]
            current_macd = data['MACD'].iloc[-1]
            current_macd_signal = data['MACD_signal'].iloc[-1]
            sma_20 = data['SMA_20'].iloc[-1]
            ema_20 = data['EMA_20'].iloc[-1]

            # Apply filters
            if not (filters['rsi_min'] <= current_rsi <= filters['rsi_max']):
                return None

            if current_adx < filters['adx_min']:
                return None

            if filters['ma_support']:
                ma_ref = sma_20 if filters['ma_type'] == 'SMA' else ema_20
                if current_price < ma_ref * (1 - filters['ma_tolerance']/100):
                    return None

            # Calculate a simple strength score
            rsi_score = ((current_rsi - filters['rsi_min']) / (filters['rsi_max'] - filters['rsi_min'])) * 30
            adx_score = min((current_adx / 40) * 25, 25)  # Max 40 ADX gives 25 points
            macd_score = 20 if current_macd > current_macd_signal else 10
            price_above_ma = 15 if (current_price > sma_20) else 0

            total_strength = min(100, rsi_score + adx_score + macd_score + price_above_ma)

            if total_strength < filters['pattern_strength_min']:
                return None

            # Calculate volume analysis
            avg_20_volume = data['Volume'].tail(20).mean()
            current_volume = data['Volume'].iloc[-1]
            volume_ratio = current_volume / avg_20_volume

            return {
                'symbol': symbol,
                'price': current_price,
                'rsi': current_rsi,
                'adx': current_adx,
                'strength': total_strength,
                'volume_ratio': volume_ratio,
                'sma_20': sma_20,
                'above_ma': current_price > sma_20,
                'timestamp': datetime.now(self.ist).isoformat()
            }

        except Exception as e:
            print(f"Error analyzing {symbol}: {str(e)}")
            return None

    def scan_stocks(self, stock_list, filters):
        """Scan a list of stocks and return matching results"""
        results = []
        total = len(stock_list)

        print(f"Starting scan of {total} stocks with filters: {json.dumps(filters, indent=2)}\n")

        for idx, symbol in enumerate(stock_list, 1):
            print(f"[{idx}/{total}] Scanning {symbol}...", end=" ")

            data = self.fetch_stock_data(symbol)
            analysis = self.analyze_stock(symbol, data, filters)

            if analysis:
                results.append(analysis)
                print(f"✓ MATCH (Strength: {analysis['strength']:.1f})")
            else:
                print("✗")

        # Sort by strength
        results.sort(key=lambda x: x['strength'], reverse=True)
        return results

def send_to_telegram(results, filters):
    """Send results to Telegram"""
    telegram_bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

    if not telegram_bot_token or not telegram_chat_id:
        print("\n⚠️  Telegram credentials not found in environment variables.")
        print("   Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to enable Telegram notifications.")
        return False

    try:
        message = format_telegram_message(results, filters)
        url = f"https://api.telegram.org/bot{telegram_bot_token}/sendMessage"
        payload = {
            'chat_id': telegram_chat_id,
            'text': message,
            'parse_mode': 'HTML'
        }

        response = requests.post(url, json=payload, timeout=10)

        if response.status_code == 200:
            print("✓ Results sent to Telegram successfully!")
            return True
        else:
            print(f"✗ Failed to send to Telegram: {response.status_code}")
            print(f"  Response: {response.text}")
            return False

    except Exception as e:
        print(f"✗ Error sending to Telegram: {str(e)}")
        return False

def format_telegram_message(results, filters):
    """Format results as Telegram message"""
    if not results:
        return "🔍 <b>NSE PCS Scanner</b>\n\n❌ No stocks matching criteria found.\n\nTimestamp: " + datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")

    message = "🔍 <b>NSE PCS Scanner Results</b>\n\n"
    message += f"📊 Found {len(results)} qualifying stocks\n"
    message += f"📋 Filters: RSI {filters['rsi_min']}-{filters['rsi_max']}, ADX>{filters['adx_min']}\n\n"

    message += "<b>Top Matches:</b>\n"

    for idx, stock in enumerate(results[:10], 1):
        symbol_clean = stock['symbol'].replace('.NS', '')
        message += f"\n{idx}. <b>{symbol_clean}</b>\n"
        message += f"   Price: ₹{stock['price']:.2f}\n"
        message += f"   Strength: {stock['strength']:.1f}%\n"
        message += f"   RSI: {stock['rsi']:.1f} | ADX: {stock['adx']:.1f}\n"
        message += f"   Vol Ratio: {stock['volume_ratio']:.2f}x | Above SMA20: {'✓' if stock['above_ma'] else '✗'}"

    if len(results) > 10:
        message += f"\n\n... and {len(results) - 10} more stocks"

    message += "\n\n🕐 " + datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    return message

def save_results_to_excel(results):
    """Save results to Excel file"""
    if not results:
        print("No results to save.")
        return

    df = pd.DataFrame(results)
    df = df[['symbol', 'price', 'strength', 'rsi', 'adx', 'volume_ratio', 'sma_20', 'above_ma']]
    df.columns = ['Stock', 'Current Price', 'Strength %', 'RSI', 'ADX', 'Volume Ratio', 'SMA20', 'Above MA']

    output_file = '/home/user/nsepcs/scan_results.xlsx'

    try:
        df.to_excel(output_file, index=False, sheet_name='Scanner Results')
        print(f"\n✓ Results saved to: {output_file}")
        return output_file
    except Exception as e:
        print(f"\n✗ Error saving to Excel: {str(e)}")
        return None

def main():
    print("=" * 60)
    print("NSE F&O PCS Scanner - Automated Runner")
    print("=" * 60)
    print(f"Started at: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S IST')}\n")

    # Initialize scanner
    scanner = StockScanner()

    # Scan stocks
    print("Phase 1: Stock Scanning")
    print("-" * 60)
    results = scanner.scan_stocks(F_AND_O_STOCKS, DEFAULT_FILTERS)

    # Print results
    print("\n" + "=" * 60)
    print("Phase 2: Results Summary")
    print("=" * 60)

    if results:
        print(f"\n✓ Found {len(results)} stocks matching criteria:\n")
        for idx, stock in enumerate(results, 1):
            print(f"{idx}. {stock['symbol']:15s} | Strength: {stock['strength']:6.1f}% | "
                  f"RSI: {stock['rsi']:6.1f} | ADX: {stock['adx']:6.1f} | "
                  f"Price: ₹{stock['price']:8.2f}")
    else:
        print("\n✗ No stocks found matching the current filter criteria.")

    # Save results
    print("\nPhase 3: Saving Results")
    print("-" * 60)
    save_results_to_excel(results)

    # Send to Telegram
    print("\nPhase 4: Sending Notifications")
    print("-" * 60)
    send_to_telegram(results, DEFAULT_FILTERS)

    print("\n" + "=" * 60)
    print("Scan completed!")
    print("=" * 60)

    return 0 if results else 1

if __name__ == "__main__":
    sys.exit(main())
