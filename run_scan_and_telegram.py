#!/usr/bin/env python3
"""
Stock scanner that runs analysis and sends filtered results to Telegram
Simplified version without external dependencies like ta-lib
"""

import os
from datetime import datetime
import requests
import numpy as np
import pandas as pd
import yfinance as yf
import pytz
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings

warnings.filterwarnings('ignore')

# Configuration
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID')
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage" if TELEGRAM_BOT_TOKEN else None

# Default stock universe
TIER_1_STOCKS = ['NIFTY.NS', 'BANKNIFTY.NS', 'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS', 'SBIN.NS', 'LT.NS', 'ITC.NS']
TIER_2_STOCKS = ['KOTAKBANK.NS', 'AXISBANK.NS', 'HCLTECH.NS', 'WIPRO.NS', 'MARUTI.NS', 'ASIANPAINT.NS', 'BHARTIARTL.NS', 'SUNPHARMA.NS', 'TATAMOTORS.NS', 'ADANIENT.NS']

# Filtering criteria
FILTER_CRITERIA = {
    'min_pattern_strength': 65,
    'min_confidence': 'MEDIUM',
    'min_rsi': 40,
    'max_rsi': 75,
    'min_adx': 20,
    'min_volume_ratio': 1.5,
}


def calculate_rsi(prices, period=14):
    """Calculate RSI indicator"""
    if len(prices) < period + 1:
        return np.full_like(prices, 50.0)

    deltas = np.diff(prices)
    seed = deltas[:period+1]
    up = seed[seed >= 0].sum() / period
    down = -seed[seed < 0].sum() / period
    rs = up / down if down != 0 else 0
    rsi = np.zeros_like(prices)
    rsi[:period] = 100. - 100. / (1. + rs)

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
        rs = up / down if down != 0 else 0
        rsi[i] = 100. - 100. / (1. + rs)

    return rsi


def calculate_adx(high, low, close, period=14):
    """Calculate ADX indicator"""
    tr1 = high - low
    tr2 = np.abs(high - np.roll(close, 1))
    tr3 = np.abs(low - np.roll(close, 1))
    tr = np.maximum(tr1, np.maximum(tr2, tr3))

    up = np.where(high - np.roll(high, 1) > np.roll(low, 1) - low, high - np.roll(high, 1), 0)
    up = np.where(up > 0, up, 0)

    down = np.where(np.roll(low, 1) - low > high - np.roll(high, 1), np.roll(low, 1) - low, 0)
    down = np.where(down > 0, down, 0)

    atr = pd.Series(tr).rolling(window=period).mean()
    di_up = 100 * (pd.Series(up).rolling(window=period).mean() / atr)
    di_down = 100 * (pd.Series(down).rolling(window=period).mean() / atr)

    dx = 100 * np.abs(di_up - di_down) / (di_up + di_down)
    dx = dx.fillna(0)
    adx = pd.Series(dx).rolling(window=period).mean()

    return adx.values


def send_telegram_message(message: str, parse_mode: str = "HTML") -> bool:
    """Send message to Telegram"""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print(f"⚠️  Telegram credentials not configured. Skipping send.")
        print(f"Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables.")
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
            print(f"❌ Failed to send Telegram message: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error sending Telegram message: {str(e)}")
        return False


def format_stock_result(result: dict) -> str:
    """Format a stock result for Telegram display"""
    symbol = result['symbol'].replace('.NS', '')
    price = result['current_price']
    rsi = result['rsi']
    adx = result['adx']
    volume_ratio = result['volume_ratio']

    # Get best pattern
    patterns = result['patterns']
    if not patterns:
        return ""

    best_pattern = max(patterns, key=lambda x: x['strength'])

    pattern_type = best_pattern['type']
    strength = best_pattern['strength']
    confidence = best_pattern['confidence']

    # Format confidence indicator
    confidence_emoji = "🟢" if confidence == "HIGH" else "🟡" if confidence == "MEDIUM" else "🔴"

    text = f"""
<b>{symbol}</b> {confidence_emoji}
Price: ₹{price:.2f}
Pattern: {pattern_type}
Strength: {strength:.1f}% | RSI: {rsi:.1f} | ADX: {adx:.1f}
Volume: {volume_ratio:.2f}x avg
━━━━━━━━━━━━━━━━━━━━━━
"""
    return text


def analyze_stock(symbol: str) -> dict:
    """Analyze a single stock"""
    try:
        # Get data
        stock = yf.Ticker(symbol)
        data = stock.history(period="3mo")

        if data is None or len(data) < 20:
            return None

        # Calculate indicators
        close = data['Close'].values
        high = data['High'].values
        low = data['Low'].values

        rsi = calculate_rsi(close)
        adx = calculate_adx(high, low, close)
        sma20 = pd.Series(close).rolling(window=20).mean()

        # Check volume
        avg_volume = data['Volume'].mean()
        current_volume = data['Volume'].iloc[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 0

        if volume_ratio < FILTER_CRITERIA['min_volume_ratio']:
            return None

        # Get current metrics
        current_price = data['Close'].iloc[-1]
        current_rsi = rsi[-1] if not np.isnan(rsi[-1]) else 50
        current_adx = adx[-1] if not np.isnan(adx[-1]) else 20
        current_sma20 = sma20.iloc[-1] if not np.isnan(sma20.iloc[-1]) else current_price

        # Check if RSI and ADX meet criteria
        if not (FILTER_CRITERIA['min_rsi'] <= current_rsi <= FILTER_CRITERIA['max_rsi']):
            return None

        if current_adx < FILTER_CRITERIA['min_adx']:
            return None

        # Pattern detection logic
        rsi_above_50 = current_rsi > 50
        adx_strong = current_adx > 25
        volume_strong = volume_ratio > 2.0
        price_above_sma20 = current_price > current_sma20

        strength = 0
        confidence = "LOW"
        pattern_type = "Bullish Momentum"

        if rsi_above_50:
            strength += 20
        if adx_strong:
            strength += 25
        if volume_strong:
            strength += 20
        if price_above_sma20:
            strength += 15

        # Add base score
        strength += 10

        if strength >= FILTER_CRITERIA['min_pattern_strength']:
            if strength >= 80:
                confidence = "HIGH"
            elif strength >= 65:
                confidence = "MEDIUM"

            patterns = [{
                'type': pattern_type,
                'strength': min(strength, 100),
                'confidence': confidence,
                'signals': [
                    f"RSI: {current_rsi:.1f}{'✓' if rsi_above_50 else ''}",
                    f"ADX: {current_adx:.1f}{'✓' if adx_strong else ''}",
                    f"Volume: {volume_ratio:.2f}x{'✓' if volume_strong else ''}",
                    f"Price > SMA20: {'Yes' if price_above_sma20 else 'No'}",
                ]
            }]

            return {
                'symbol': symbol,
                'current_price': current_price,
                'volume_ratio': volume_ratio,
                'rsi': current_rsi,
                'adx': current_adx,
                'patterns': patterns
            }

        return None

    except Exception as e:
        print(f"⚠️  {symbol}: {str(e)}")
        return None


def run_scan(stocks: list = None, liquidity_tier: int = 1) -> list:
    """Run stock scan and return filtered results"""

    if stocks is None:
        # Use default stocks based on tier
        if liquidity_tier == 1:
            stocks = TIER_1_STOCKS
        elif liquidity_tier == 2:
            stocks = TIER_1_STOCKS + TIER_2_STOCKS
        else:
            stocks = TIER_1_STOCKS + TIER_2_STOCKS

    print(f"🔍 Starting scan of {len(stocks)} stocks...")

    results = []

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(analyze_stock, symbol): symbol for symbol in stocks}

        completed = 0
        for future in as_completed(futures):
            completed += 1
            symbol = futures[future]

            try:
                result = future.result()
                if result:
                    results.append(result)
                    print(f"✅ {symbol.replace('.NS', '')} - Strength: {max(p['strength'] for p in result['patterns']):.1f}%")
            except Exception as e:
                print(f"❌ Error analyzing {symbol}: {str(e)}")

            print(f"Progress: {completed}/{len(stocks)}")

    # Sort by pattern strength
    results.sort(key=lambda x: max(p['strength'] for p in x['patterns']), reverse=True)

    print(f"\n✅ Found {len(results)} stocks meeting filter criteria")

    return results


def format_telegram_report(results: list) -> str:
    """Format results for Telegram"""
    if not results:
        return "❌ No stocks found meeting the filter criteria today"

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    message = f"""
<b>📈 NSE F&O PCS SCANNER REPORT</b>
<b>Time:</b> {timestamp}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

<b>🎯 FILTER CRITERIA:</b>
• Min Strength: {FILTER_CRITERIA['min_pattern_strength']}%
• Min Confidence: {FILTER_CRITERIA['min_confidence']}
• RSI Range: {FILTER_CRITERIA['min_rsi']}-{FILTER_CRITERIA['max_rsi']}
• Min ADX: {FILTER_CRITERIA['min_adx']}
• Min Volume: {FILTER_CRITERIA['min_volume_ratio']}x

<b>✅ RESULTS: {len(results)} Stocks Found</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

    for i, result in enumerate(results[:10], 1):
        message += format_stock_result(result)

    if len(results) > 10:
        message += f"\n📊 <b>... and {len(results) - 10} more stocks</b>\n"

    message += """━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️ <i>Disclaimer: For educational purposes. Not financial advice.</i>"""

    return message


def main():
    """Main execution"""
    print("=" * 60)
    print("NSE F&O PCS Scanner with Telegram Integration")
    print("=" * 60)

    # Run scan
    results = run_scan(liquidity_tier=2)

    # Format and send telegram
    if results:
        message = format_telegram_report(results)
        print(f"\n📱 Formatting message for Telegram...")
        print(message)
        print(f"\n📤 Sending to Telegram...")
        send_telegram_message(message)
    else:
        message = format_telegram_report([])
        print(f"\n{message}")

    print("\n✅ Scan complete!")

    return results


if __name__ == "__main__":
    main()
