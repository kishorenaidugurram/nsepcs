#!/usr/bin/env python3
"""
NSE F&O PCS Scanner with Telegram Integration
Sends qualifying stocks to Telegram automatically
"""

import os
import sys
import yfinance as yf
import pandas as pd
import numpy as np
import pandas_ta as ta
from datetime import datetime
import pytz
import requests
import warnings
warnings.filterwarnings('ignore')

# Configuration
STOCKS_TO_SCAN = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS',
    'SBIN.NS', 'LT.NS', 'KOTAKBANK.NS', 'AXISBANK.NS', 'MARUTI.NS',
    'ASIANPAINT.NS', 'WIPRO.NS', 'ONGC.NS', 'NTPC.NS', 'POWERGRID.NS',
    'TATASTEEL.NS', 'TATAMOTORS.NS', 'HCLTECH.NS', 'TECHM.NS', 'SUNPHARMA.NS',
    'BAJFINANCE.NS', 'BAJAJFINSV.NS', 'INDUSINDBK.NS', 'HINDUNILVR.NS', 'ITC.NS',
    'BHARTIARTL.NS', 'GRASIM.NS', 'EICHERMOT.NS', 'HEROMOTOCO.NS', 'HINDALCO.NS',
]

class NSEScanner:
    def __init__(self):
        self.ist = pytz.timezone('Asia/Kolkata')
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN', '')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID', '')

    def get_stock_data(self, symbol):
        """Fetch stock data with technical indicators"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="3mo")

            if len(data) < 20:
                return None

            # Calculate indicators
            data['RSI'] = ta.rsi(data['Close'], length=14)
            data['MACD'] = ta.macd(data['Close'])['MACD_12_26_9']
            data['SMA_20'] = ta.sma(data['Close'], length=20)
            data['SMA_50'] = ta.sma(data['Close'], length=50)
            data['BB'] = ta.bbands(data['Close'], length=20)
            data['ADX'] = ta.adx(data['High'], data['Low'], data['Close'])['ADX_14']

            return data
        except:
            return None

    def analyze_stock(self, symbol, data):
        """Analyze stock for trading opportunities"""
        if data is None or len(data) < 20:
            return None

        try:
            current = data.iloc[-1]
            close = current['Close']
            rsi = current['RSI']
            sma20 = current['SMA_20']
            sma50 = current['SMA_50']
            volume = current['Volume']
            avg_volume = data['Volume'].tail(20).mean()

            # Filter criteria
            volume_ratio = volume / avg_volume

            # Check if stock meets criteria
            # Criteria: Volume > 1.5x average, RSI 40-70, Price above SMA50
            if volume_ratio >= 1.5 and 40 <= rsi <= 70 and close > sma50:
                strength = self._calculate_strength(data, current)
                return {
                    'symbol': symbol,
                    'price': close,
                    'rsi': rsi,
                    'volume': volume_ratio,
                    'strength': strength,
                    'signal': self._get_signal(data, current)
                }
        except:
            pass

        return None

    def _calculate_strength(self, data, current):
        """Calculate signal strength (0-100)"""
        strength = 50

        try:
            rsi = current['RSI']
            close = current['Close']
            sma20 = current['SMA_20']
            sma50 = current['SMA_50']

            # RSI strength
            if 45 <= rsi <= 65:
                strength += 15

            # MA alignment
            if close > sma20 > sma50:
                strength += 20
            elif close > sma20:
                strength += 10

            # Volume confirmation
            volume_ratio = current['Volume'] / data['Volume'].tail(20).mean()
            if volume_ratio >= 3:
                strength += 15
            elif volume_ratio >= 2:
                strength += 10

            return min(strength, 100)
        except:
            return strength

    def _get_signal(self, data, current):
        """Get trading signal description"""
        signals = []

        try:
            rsi = current['RSI']
            close = current['Close']
            sma20 = current['SMA_20']

            if 40 <= rsi <= 50:
                signals.append("RSI gaining strength")
            elif 50 < rsi <= 65:
                signals.append("RSI bullish")

            if close > sma20:
                signals.append("Above SMA20")

            volume_ratio = current['Volume'] / data['Volume'].tail(20).mean()
            if volume_ratio >= 2:
                signals.append("High volume")

            return ", ".join(signals) if signals else "Technical alert"
        except:
            return "Technical alert"

    def format_telegram_message(self, results):
        """Format results for Telegram"""
        if not results:
            return "❌ No stocks found matching filter criteria today."

        timestamp = datetime.now(self.ist).strftime('%Y-%m-%d %H:%M IST')
        msg = f"🎯 *NSE F&O Scanner* - {timestamp}\n"
        msg += f"📊 Found {len(results)} stocks:\n\n"

        for i, r in enumerate(results[:20], 1):
            symbol = r['symbol'].replace('.NS', '')
            msg += f"{i}. *{symbol}* - ₹{r['price']:.2f}\n"
            msg += f"   📈 RSI: {r['rsi']:.0f} | Volume: {r['volume']:.1f}x\n"
            msg += f"   💪 Strength: {r['strength']:.0f}% | {r['signal']}\n\n"

        return msg

    def send_telegram(self, message):
        """Send message to Telegram"""
        if not self.telegram_token or not self.telegram_chat_id:
            print("⚠️ Telegram not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
            return False

        try:
            url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
            data = {
                'chat_id': self.telegram_chat_id,
                'text': message,
                'parse_mode': 'Markdown'
            }
            response = requests.post(url, data=data, timeout=10)
            if response.status_code == 200:
                print("✅ Telegram message sent!")
                return True
            else:
                print(f"❌ Telegram error: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Error sending Telegram: {e}")
            return False

    def run_scan(self):
        """Run the scanner"""
        print(f"🎯 NSE F&O PCS Scanner")
        print(f"📅 {datetime.now(self.ist).strftime('%Y-%m-%d %H:%M:%S IST')}\n")
        print(f"🔍 Scanning {len(STOCKS_TO_SCAN)} stocks...\n")

        results = []

        for i, symbol in enumerate(STOCKS_TO_SCAN, 1):
            clean = symbol.replace('.NS', '')
            print(f"[{i:2d}/{len(STOCKS_TO_SCAN)}] {clean:12s}", end=' ')

            try:
                data = self.get_stock_data(symbol)
                analysis = self.analyze_stock(symbol, data)

                if analysis:
                    results.append(analysis)
                    print(f"✅ Strength: {analysis['strength']:.0f}%")
                else:
                    print("❌ No signal")
            except Exception as e:
                print(f"⚠️ {str(e)[:20]}")

        # Sort by strength
        results.sort(key=lambda x: x['strength'], reverse=True)

        print(f"\n{'='*70}")
        print(f"✅ Found {len(results)} qualifying stocks\n")

        return results

def main():
    """Main entry point"""
    scanner = NSEScanner()

    # Run scan
    results = scanner.run_scan()

    # Format and send message
    message = scanner.format_telegram_message(results)

    print("📱 Message:")
    print(message)
    print()

    # Send to Telegram
    if results:
        scanner.send_telegram(message)
    else:
        print("No results to send")

if __name__ == "__main__":
    main()
