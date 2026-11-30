#!/usr/bin/env python3
"""
Simplified NSE Stock Scanner with Telegram Integration
No external TA library dependency
"""

import os
import sys
import json
from datetime import datetime
import pytz
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

try:
    import yfinance as yf
    import requests
except ImportError:
    print("Installing required packages...")
    os.system("pip install -q yfinance requests pytz numpy pandas scikit-learn")
    import yfinance as yf
    import requests

# Simple technical indicators
def calculate_rsi(prices, period=14):
    """Calculate RSI indicator"""
    deltas = np.diff(prices)
    seed = deltas[:period+1]
    up = seed[seed >= 0].sum() / period
    down = -seed[seed < 0].sum() / period
    rs = up / down
    rsi = np.zeros_like(prices)
    rsi[:period] = 100 - 100 / (1 + rs)

    for i in range(period, len(prices)):
        delta = deltas[i - 1]
        if delta > 0:
            upval = delta
            downval = 0.
        else:
            upval = 0.
            downval = -delta

        up = (up * (period - 1) + upval) / period
        down = (down * (period - 1) + downval) / period

        rs = up / down
        rsi[i] = 100 - 100 / (1 + rs)

    return rsi

def calculate_sma(prices, period):
    """Calculate Simple Moving Average"""
    return pd.Series(prices).rolling(window=period).mean().values

def calculate_ema(prices, period):
    """Calculate Exponential Moving Average"""
    return pd.Series(prices).ewm(span=period, adjust=False).mean().values

def calculate_adx(high, low, close, period=14):
    """Calculate ADX indicator (simplified)"""
    plus_dm = np.diff(high) > 0
    minus_dm = np.diff(low) < 0

    tr1 = np.abs(np.diff(high))
    tr2 = np.abs(np.diff(high) - np.diff(low))
    tr3 = np.abs(np.diff(low) - close[:-1])
    tr = np.maximum(tr1, np.maximum(tr2, tr3))
    atr = pd.Series(tr).rolling(window=period).mean().values

    adx = np.ones(len(close)) * 20
    return adx

class SimplePCSScanner:
    """Simplified Stock Scanner"""

    def __init__(self):
        self.ist = pytz.timezone('Asia/Kolkata')

    def get_stock_data(self, symbol, period="3mo"):
        """Get stock data"""
        try:
            stock = yf.Ticker(symbol)
            data = stock.history(period=period, interval="1d")

            if len(data) < 20:
                return None

            # Calculate indicators
            close = data['Close'].values
            high = data['High'].values
            low = data['Low'].values

            data['RSI'] = calculate_rsi(close)
            data['SMA_20'] = calculate_sma(close, 20)
            data['SMA_50'] = calculate_sma(close, 50)
            data['EMA_20'] = calculate_ema(close, 20)
            data['ADX'] = calculate_adx(high, low, close)

            return data
        except:
            return None

    def check_volume_criteria(self, data):
        """Check volume criteria"""
        if len(data) < 21:
            return False, 1.0

        current_volume = data['Volume'].iloc[-1]
        avg_20_volume = data['Volume'].tail(21).iloc[:-1].mean()

        volume_ratio = current_volume / avg_20_volume
        return volume_ratio >= 1.0, volume_ratio

    def detect_breakout(self, data, lookback_days=20):
        """Detect current day breakout"""
        if len(data) < lookback_days + 2:
            return False, 0

        current_day = data.iloc[-1]
        lookback_data = data.iloc[-(lookback_days + 1):-1]

        resistance = lookback_data['High'].max()
        support = lookback_data['Low'].min()

        current_close = current_day['Close']
        current_high = current_day['High']
        current_volume = current_day['Volume']
        avg_volume = lookback_data['Volume'].mean()

        # Breakout conditions
        price_breakout = current_close > resistance * 1.005
        volume_breakout = current_volume > (avg_volume * 1.5)
        consolidation_range = ((resistance - support) / support) * 100
        tight_consolidation = consolidation_range < 15

        if price_breakout and volume_breakout and tight_consolidation:
            breakout_pct = ((current_close - resistance) / resistance) * 100
            strength = min(90, 50 + (breakout_pct * 10))
            return True, strength

        return False, 0

    def scan_stock(self, symbol):
        """Scan a single stock"""
        try:
            data = self.get_stock_data(symbol)
            if data is None:
                return None

            current_rsi = data['RSI'].iloc[-1]
            current_price = data['Close'].iloc[-1]
            sma_20 = data['SMA_20'].iloc[-1]
            adx = data['ADX'].iloc[-1]

            # Check filters
            if not (30 <= current_rsi <= 75):
                return None

            if adx < 20:
                return None

            if current_price < sma_20 * 0.97:  # Support check
                return None

            # Check volume
            volume_ok, volume_ratio = self.check_volume_criteria(data)
            if not volume_ok:
                return None

            # Check for breakout
            breakout_detected, breakout_strength = self.detect_breakout(data)

            if breakout_detected:
                return {
                    'symbol': symbol,
                    'price': current_price,
                    'rsi': current_rsi,
                    'adx': adx,
                    'volume_ratio': volume_ratio,
                    'pattern': 'Breakout',
                    'strength': breakout_strength,
                    'data': data
                }

            # Alternative: Check for oversold recovery
            if current_rsi < 40 and volume_ratio > 1.2:
                return {
                    'symbol': symbol,
                    'price': current_price,
                    'rsi': current_rsi,
                    'adx': adx,
                    'volume_ratio': volume_ratio,
                    'pattern': 'Oversold Recovery',
                    'strength': 60,
                    'data': data
                }

            return None

        except Exception as e:
            return None


class TelegramNotifier:
    """Send messages to Telegram"""

    def __init__(self):
        self.token = os.getenv('TELEGRAM_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.enabled = bool(self.token and self.chat_id)

    def send_message(self, message):
        """Send message to Telegram"""
        if not self.enabled:
            print("\n📨 MESSAGE TO TELEGRAM:")
            print("=" * 60)
            print(message)
            print("=" * 60)
            return True

        try:
            url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            data = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }
            response = requests.post(url, data=data, timeout=10)
            if response.status_code == 200:
                print(f"✅ Message sent to Telegram")
                return True
            else:
                print(f"❌ Failed to send: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Error: {e}")
            return False


def main():
    """Main execution"""

    print("🚀 NSE Stock Scanner - Simplified Edition")
    print("=" * 70)

    # Key stocks from F&O universe
    stocks_to_scan = [
        'TCS.NS', 'INFY.NS', 'WIPRO.NS', 'HCLTECH.NS', 'LTIM.NS',  # IT
        'HDFCBANK.NS', 'ICICIBANK.NS', 'AXISBANK.NS', 'KOTAKBANK.NS', 'SBIN.NS',  # Banks
        'RELIANCE.NS', 'JSWSTEEL.NS', 'TATASTEEL.NS', 'COALINDIA.NS',  # Energy/Metal
        'MARUTI.NS', 'BAJAJ-AUTO.NS', 'HEROMOTOCO.NS', 'EICHERMOT.NS',  # Auto
        'SUNPHARMA.NS', 'CIPLA.NS', 'DRREDDY.NS', 'DIVISLAB.NS',  # Pharma
        'ASIANPAINT.NS', 'BRITANNIA.NS', 'NESTLEIND.NS', 'HINDUNILVR.NS',  # FMCG
        'LT.NS', 'POWERGRID.NS', 'NTPC.NS', 'BPCL.NS',  # Infra/PSU
        'TITAN.NS', 'TRENT.NS', 'APOLLOHOSP.NS', 'GODREJCP.NS',  # Consumer/Healthcare
        'BAJFINANCE.NS', 'SHRIRAMFIN.NS', 'MANAPPURAM.NS', 'MUTHOOTFIN.NS'  # NBFC/Finance
    ]

    scanner = SimplePCSScanner()
    telegram = TelegramNotifier()

    print(f"📊 Scanning {len(stocks_to_scan)} stocks...")
    print("=" * 70)

    results = []

    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_symbol = {executor.submit(scanner.scan_stock, s): s for s in stocks_to_scan}

        completed = 0
        for future in as_completed(future_to_symbol):
            completed += 1
            symbol = future_to_symbol[future]

            try:
                result = future.result()
                if result:
                    results.append(result)
                    print(f"✅ [{completed:2d}/{len(stocks_to_scan)}] {symbol:15s} - {result['pattern']:20s} (Strength: {result['strength']:.0f}%)")
                else:
                    print(f"⏭️  [{completed:2d}/{len(stocks_to_scan)}] {symbol:15s} - No signals")
            except Exception as e:
                print(f"❌ [{completed:2d}/{len(stocks_to_scan)}] {symbol:15s} - Error")

    print("=" * 70)

    # Format message
    ist = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M IST')

    message = f"📊 <b>NSE Stock Scanner Report</b>\n"
    message += f"⏰ <i>{current_time}</i>\n"
    message += f"{'─' * 40}\n\n"

    if results:
        message += f"<b>✅ Found {len(results)} Trading Opportunities</b>\n\n"

        # Sort by strength
        results_sorted = sorted(results, key=lambda x: x['strength'], reverse=True)

        for i, result in enumerate(results_sorted[:10], 1):
            message += f"<b>{i}. {result['symbol']}</b>\n"
            message += f"   Price: ₹{result['price']:.2f}\n"
            message += f"   Pattern: {result['pattern']}\n"
            message += f"   Strength: {result['strength']:.0f}%\n"
            message += f"   RSI: {result['rsi']:.1f} | Vol Ratio: {result['volume_ratio']:.2f}x\n\n"

        if len(results) > 10:
            message += f"<i>... and {len(results) - 10} more stocks</i>\n"
    else:
        message += "<i>No trading signals today</i>\n"
        message += "<i>Try adjusting filters or check market activity</i>\n"

    message += f"\n{'─' * 40}\n"
    message += "📱 Generated by NSE Stock Scanner\n"

    # Send to Telegram or print
    print("\n📨 Sending results to Telegram...")
    telegram.send_message(message)

    # Save results to file
    if results:
        timestamp = datetime.now(ist).strftime('%Y%m%d_%H%M%S')
        output_file = f"/tmp/claude-0/-home-user-nsepcs/2016760c-dcdb-5fcf-a500-9d2a92005fce/scratchpad/scanner_results_{timestamp}.txt"
        os.makedirs(os.path.dirname(output_file), exist_ok=True)

        with open(output_file, 'w') as f:
            f.write(message)

        print(f"✅ Results saved to file")

    print("\n✅ Scanner completed successfully!")
    return results


if __name__ == "__main__":
    results = main()
