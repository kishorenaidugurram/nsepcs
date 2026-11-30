#!/usr/bin/env python3
"""
Standalone NSE F&O Stock Scanner with Telegram Integration
Runs the scanner with default filters and sends results to Telegram
"""

import os
import sys
import json
from datetime import datetime
import pytz
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

# Import from streamlit_app
from streamlit_app import (
    ProfessionalPCSScanner,
    COMPLETE_NSE_FO_UNIVERSE,
    fetch_stock_data_cached,
    fetch_weekly_data_cached
)

# Telegram imports
try:
    import requests
except ImportError:
    print("Installing requests...")
    os.system("pip install -q requests")
    import requests

class TelegramNotifier:
    """Send messages to Telegram"""

    def __init__(self):
        self.token = os.getenv('TELEGRAM_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.enabled = bool(self.token and self.chat_id)

        if not self.enabled:
            print("⚠️  Telegram not configured. Set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID environment variables.")

    def send_message(self, message):
        """Send message to Telegram"""
        if not self.enabled:
            print("Would send to Telegram:")
            print(message)
            return False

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
                print(f"❌ Failed to send message: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Error sending to Telegram: {e}")
            return False

    def send_file(self, file_path, caption=""):
        """Send file to Telegram"""
        if not self.enabled:
            print(f"Would send file to Telegram: {file_path}")
            return False

        try:
            url = f"https://api.telegram.org/bot{self.token}/sendDocument"
            with open(file_path, 'rb') as f:
                files = {'document': f}
                data = {
                    'chat_id': self.chat_id,
                    'caption': caption
                }
                response = requests.post(url, files=files, data=data, timeout=30)

            if response.status_code == 200:
                print(f"✅ File sent to Telegram")
                return True
            else:
                print(f"❌ Failed to send file: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Error sending file to Telegram: {e}")
            return False


def run_scanner_with_defaults():
    """Run scanner with default filters and return results"""

    print("🚀 Starting NSE Stock Scanner...")
    print("=" * 60)

    # Initialize scanner and Telegram
    scanner = ProfessionalPCSScanner()
    telegram = TelegramNotifier()

    # Get market sentiment
    print("📊 Analyzing market sentiment...")
    sentiment_data = scanner.get_market_sentiment_indicators()
    overall_sentiment = sentiment_data.get('overall', {})

    # Default filters (using recommended settings)
    filters = {
        'stocks_to_scan': COMPLETE_NSE_FO_UNIVERSE,
        'rsi_min': 30,
        'rsi_max': 75,
        'adx_min': 20,
        'ma_support': True,
        'ma_type': 'EMA',
        'ma_tolerance': 3,
        'min_volume_ratio': 1.2,
        'volume_breakout_ratio': 2.0,
        'lookback_days': 20,
        'pattern_strength_min': 65,
        'pattern_filters': {
            'current_day_breakout': True,
            'cup_and_handle': True,
            'flat_base': True,
            'bump_and_run': True,
            'rectangle_bottom': True,
            'rectangle_top': True,
            'head_shoulders_bottom': True,
            'double_bottom': True,
            'three_rising_valleys': True,
            'rounding_bottom': True,
            'rounding_top_upside': True,
            'inverted_scallop': True,
        },
        'pattern_priority': 'All Patterns (Comprehensive)',
        'analysis_mode': 'Daily + Weekly Combined (Recommended)',
        'enable_daily_analysis': True,
        'enable_weekly_validation': True,
    }

    # Collect results
    results = []
    total_stocks = len(filters['stocks_to_scan'])

    print(f"📈 Scanning {total_stocks} stocks...")
    print(f"🎯 Pattern Strength Minimum: {filters['pattern_strength_min']}%")
    print(f"📊 RSI Range: {filters['rsi_min']}-{filters['rsi_max']}")
    print(f"📌 ADX Minimum: {filters['adx_min']}")

    # Scan stocks with threading
    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_symbol = {}

        for symbol in filters['stocks_to_scan']:
            future = executor.submit(scan_single_stock, scanner, symbol, filters)
            future_to_symbol[future] = symbol

        completed = 0
        for future in as_completed(future_to_symbol):
            completed += 1
            symbol = future_to_symbol[future]

            try:
                result = future.result()
                if result and result.get('patterns'):
                    results.append(result)
                    print(f"✅ [{completed}/{total_stocks}] {symbol} - {len(result['patterns'])} patterns found")
                else:
                    print(f"⏭️  [{completed}/{total_stocks}] {symbol} - No patterns")
            except Exception as e:
                print(f"❌ [{completed}/{total_stocks}] {symbol} - Error: {str(e)[:50]}")

    print("=" * 60)
    print(f"🎯 Scan Complete! Found {len(results)} stocks with patterns")

    return results, scanner, telegram, filters, sentiment_data


def scan_single_stock(scanner, symbol, filters):
    """Scan a single stock for patterns"""
    try:
        # Get stock data
        data = fetch_stock_data_cached(symbol, period="3mo")
        if data is None or len(data) < 20:
            return None

        # Get weekly data if needed
        weekly_data = None
        if filters.get('enable_weekly_validation'):
            weekly_data = fetch_weekly_data_cached(symbol, period="6mo")

        # Detect patterns
        pattern_result = scanner.detect_patterns(data, symbol, filters)

        if pattern_result and pattern_result.get('patterns'):
            return {
                'symbol': symbol,
                'patterns': pattern_result['patterns'],
                'pattern_data': pattern_result.get('pattern_data', {}),
                'data': data,
                'weekly_data': weekly_data,
                'current_price': data['Close'].iloc[-1] if len(data) > 0 else None,
            }
        return None

    except Exception as e:
        return None


def format_telegram_message(results, scanner, filters, sentiment_data):
    """Format results as Telegram message"""

    ist = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M IST')

    # Header
    message = f"📊 <b>NSE F&O Stock Scanner Report</b>\n"
    message += f"⏰ <i>{current_time}</i>\n"
    message += f"{'─' * 40}\n\n"

    # Market Sentiment
    overall_sentiment = sentiment_data.get('overall', {})
    sentiment_level = overall_sentiment.get('sentiment', 'NEUTRAL')
    emoji = '🟢' if sentiment_level == 'BULLISH' else '🟡' if sentiment_level == 'NEUTRAL' else '🔴'
    message += f"{emoji} <b>Market Sentiment:</b> {sentiment_level}\n"
    message += f"<i>{overall_sentiment.get('pcs_recommendation', '')}</i>\n\n"

    # Results Summary
    message += f"<b>✅ Results Summary</b>\n"
    message += f"Stocks Found: <b>{len(results)}</b>\n"
    message += f"Scan Range: {filters['rsi_min']}-{filters['rsi_max']} RSI\n"
    message += f"ADX Min: {filters['adx_min']}\n"
    message += f"Pattern Strength: ≥{filters['pattern_strength_min']}%\n\n"

    # Top Results (first 15 by pattern strength)
    if results:
        message += f"<b>🎯 Top Stocks (Max 15)</b>\n"
        message += f"{'─' * 40}\n"

        sorted_results = sorted(
            results,
            key=lambda x: max([p.get('strength', 0) for p in x.get('patterns', [])], default=0),
            reverse=True
        )[:15]

        for i, result in enumerate(sorted_results, 1):
            symbol = result['symbol']
            price = result.get('current_price', 'N/A')
            patterns = result.get('patterns', [])

            if patterns:
                top_pattern = patterns[0]
                pattern_name = top_pattern.get('name', 'Unknown')
                strength = top_pattern.get('strength', 0)

                message += f"{i}. <b>{symbol}</b>\n"
                message += f"   Price: {price}\n"
                message += f"   Pattern: {pattern_name}\n"
                message += f"   Strength: {strength}%\n"
                if len(patterns) > 1:
                    message += f"   Also: {', '.join([p.get('name', 'Unknown') for p in patterns[1:3]])}\n"
                message += "\n"
    else:
        message += "❌ <b>No stocks matched the criteria today</b>\n"
        message += "<i>Try adjusting filters or check market activity</i>\n"

    message += f"\n{'─' * 40}\n"
    message += "📱 Generated by NSE Stock Scanner\n"

    return message


def save_results_csv(results):
    """Save results to CSV file"""
    if not results:
        print("⚠️  No results to save")
        return None

    ist = pytz.timezone('Asia/Kolkata')
    timestamp = datetime.now(ist).strftime('%Y%m%d_%H%M%S')
    filename = f"/tmp/claude-0/-home-user-nsepcs/2016760c-dcdb-5fcf-a500-9d2a92005fce/scratchpad/scanner_results_{timestamp}.csv"

    # Create data for CSV
    data = []
    for result in results:
        symbol = result['symbol']
        price = result.get('current_price', 'N/A')
        patterns = result.get('patterns', [])

        for pattern in patterns:
            data.append({
                'Symbol': symbol,
                'Price': price,
                'Pattern': pattern.get('name', 'Unknown'),
                'Strength': pattern.get('strength', 0),
                'Timestamp': datetime.now(ist).isoformat()
            })

    if data:
        df = pd.DataFrame(data)
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        df.to_csv(filename, index=False)
        print(f"✅ Results saved to {filename}")
        return filename

    return None


def main():
    """Main execution"""

    print("🚀 NSE Stock Scanner - Telegram Edition")
    print("=" * 60)

    # Check Telegram config
    token = os.getenv('TELEGRAM_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')

    if not token or not chat_id:
        print("\n⚠️  IMPORTANT: Telegram credentials not found!")
        print("Set environment variables:")
        print("  export TELEGRAM_TOKEN='your_bot_token'")
        print("  export TELEGRAM_CHAT_ID='your_chat_id'")
        print("\nRunning in demo mode (messages will be printed instead)\n")

    # Run scanner
    results, scanner, telegram, filters, sentiment_data = run_scanner_with_defaults()

    # Format and send message
    message = format_telegram_message(results, scanner, filters, sentiment_data)

    print("\n📨 Sending results to Telegram...")
    print("=" * 60)
    telegram.send_message(message)

    # Save CSV results
    if results:
        csv_file = save_results_csv(results)
        if csv_file and telegram.enabled:
            print("\n📎 Sending results file...")
            telegram.send_file(csv_file, caption="📊 Scanner Results (CSV)")

    print("=" * 60)
    print("✅ Scanner completed successfully!")


if __name__ == "__main__":
    main()
