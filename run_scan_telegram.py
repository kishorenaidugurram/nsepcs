#!/usr/bin/env python3
"""
NSE F&O PCS Scanner - Automated Daily Run with Telegram Integration
Runs the stock scanning analysis and sends results to Telegram
"""

import sys
import os
import requests
import pandas as pd
from datetime import datetime
import pytz

# Add the repo to path
sys.path.insert(0, '/home/user/nsepcs')

from streamlit_app import ProfessionalPCSScanner, COMPLETE_NSE_FO_UNIVERSE

# Configuration
IST = pytz.timezone('Asia/Kolkata')

# Default filter settings (can be customized)
DEFAULT_CONFIG = {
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
        'head_shoulders_bottom': True,
        'double_bottom': True,
        'three_rising_valleys': True,
        'rounding_bottom': True,
    },
    'pattern_priority': 'All Patterns (Comprehensive)',
    'analysis_mode': 'Daily + Weekly Combined (Recommended)',
    'enable_daily_analysis': True,
    'enable_weekly_validation': True,
}

def get_telegram_credentials():
    """Get Telegram bot token and chat ID from environment"""
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')

    if not token or not chat_id:
        print("⚠️  Warning: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set")
        print("   Set these environment variables to send results to Telegram")
        return None, None

    return token, chat_id

def send_to_telegram(message, token, chat_id, parse_mode='HTML'):
    """Send message to Telegram"""
    if not token or not chat_id:
        print(f"❌ Cannot send to Telegram - credentials missing")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    # Telegram has message length limit of 4096 characters
    # Split long messages
    max_length = 4000

    if len(message) > max_length:
        # Split into chunks
        messages = []
        current = ""

        for line in message.split('\n'):
            if len(current) + len(line) + 1 > max_length:
                if current:
                    messages.append(current)
                current = line
            else:
                current += ('\n' + line if current else line)

        if current:
            messages.append(current)

        # Send each chunk
        for msg in messages:
            try:
                payload = {
                    'chat_id': chat_id,
                    'text': msg,
                    'parse_mode': parse_mode,
                    'disable_web_page_preview': True
                }
                response = requests.post(url, json=payload, timeout=10)
                if response.status_code != 200:
                    print(f"❌ Telegram send failed: {response.status_code}")
                    return False
            except Exception as e:
                print(f"❌ Error sending to Telegram: {str(e)}")
                return False

        return True
    else:
        try:
            payload = {
                'chat_id': chat_id,
                'text': message,
                'parse_mode': parse_mode,
                'disable_web_page_preview': True
            }
            response = requests.post(url, json=payload, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Error sending to Telegram: {str(e)}")
            return False

def run_scan(stocks, config):
    """Run the PCS scan on given stocks"""
    scanner = ProfessionalPCSScanner()
    results = []

    total_stocks = len(stocks)
    print(f"🔍 Scanning {total_stocks} stocks...")

    for i, symbol in enumerate(stocks):
        progress = ((i + 1) / total_stocks) * 100
        clean_symbol = symbol.replace('.NS', '')
        print(f"[{progress:.0f}%] Analyzing {clean_symbol}... ({i+1}/{total_stocks})")

        try:
            # Get recent data
            data = scanner.get_stock_data(symbol, period="3mo")
            if data is None:
                continue

            # Check volume
            volume_ok, volume_ratio, volume_details = scanner.check_volume_criteria(
                data, config['min_volume_ratio']
            )
            if not volume_ok:
                continue

            # Detect patterns
            patterns = scanner.detect_patterns(data, symbol, config)
            if not patterns:
                continue

            # Get current metrics
            current_price = data['Close'].iloc[-1]
            current_rsi = data['RSI'].iloc[-1]
            current_adx = data['ADX'].iloc[-1]

            stock_result = {
                'symbol': symbol,
                'clean_symbol': clean_symbol,
                'current_price': current_price,
                'volume_ratio': volume_ratio,
                'rsi': current_rsi,
                'adx': current_adx,
                'patterns': patterns,
                'max_strength': max(p['strength'] for p in patterns),
            }

            results.append(stock_result)

        except Exception as e:
            print(f"  Error processing {clean_symbol}: {str(e)}")
            continue

    # Sort by pattern strength
    results.sort(key=lambda x: x['max_strength'], reverse=True)

    return results

def format_telegram_message(results, config):
    """Format results for Telegram"""
    current_time = datetime.now(IST)

    if not results:
        message = f"""
<b>📊 NSE F&O PCS Scanner - Daily Run</b>

<b>⏰ Time:</b> {current_time.strftime('%Y-%m-%d %H:%M IST')}

<b>❌ No stocks found matching the criteria</b>

<b>Filter Settings:</b>
• RSI Range: {config['rsi_min']} - {config['rsi_max']}
• ADX Min: {config['adx_min']}
• Min Volume: {config['min_volume_ratio']}x
• Pattern Strength: {config['pattern_strength_min']}%

Try adjusting filters for broader results.
"""
        return message

    # Header
    message = f"""<b>📊 NSE F&O PCS Scanner - Daily Results</b>
<b>⏰ Time:</b> {current_time.strftime('%Y-%m-%d %H:%M IST')}

<b>✅ Found {len(results)} qualifying stocks</b>

<b>Filter Settings:</b>
• RSI Range: {config['rsi_min']}-{config['rsi_max']}
• ADX Min: {config['adx_min']}
• Min Volume: {config['min_volume_ratio']}x
• Pattern Strength: {config['pattern_strength_min']}%

"""

    # Stock details (top 10)
    top_results = results[:10]

    message += "<b>Top Performing Stocks:</b>\n"

    for idx, result in enumerate(top_results, 1):
        symbol = result['clean_symbol']
        price = result['current_price']
        strength = result['max_strength']
        rsi = result['rsi']
        volume = result['volume_ratio']
        patterns = len(result['patterns'])

        # Confidence level
        if strength >= 85:
            confidence = "🟢 HIGH"
        elif strength >= 70:
            confidence = "🟡 MEDIUM"
        else:
            confidence = "🔴 LOW"

        # Pattern types
        pattern_names = ', '.join([p['type'].split('(')[0].strip() for p in result['patterns'][:2]])

        message += f"""
{idx}. <b>{symbol}</b> - ₹{price:.2f}
   {confidence} | Strength: {strength:.0f}% | RSI: {rsi:.0f} | Vol: {volume:.1f}x
   Patterns: {pattern_names}"""

    # Summary statistics
    avg_strength = sum(r['max_strength'] for r in results) / len(results)
    high_confidence = sum(1 for r in results if r['max_strength'] >= 85)

    message += f"""

<b>Summary Statistics:</b>
• Total Stocks: {len(results)}
• High Confidence (85%+): {high_confidence}
• Avg Strength: {avg_strength:.1f}%

📈 <i>Top picks shown above. Run full scan for complete details.</i>
"""

    return message

def save_results_to_csv(results):
    """Save results to CSV file"""
    if not results:
        return None

    data = []
    for result in results:
        pattern_names = ', '.join([p['type'] for p in result['patterns']])
        confidence = 'HIGH' if result['max_strength'] >= 85 else 'MEDIUM' if result['max_strength'] >= 70 else 'LOW'

        data.append({
            'Symbol': result['clean_symbol'],
            'Price': f"{result['current_price']:.2f}",
            'Strength': f"{result['max_strength']:.1f}%",
            'Confidence': confidence,
            'RSI': f"{result['rsi']:.1f}",
            'ADX': f"{result['adx']:.1f}",
            'Volume': f"{result['volume_ratio']:.2f}x",
            'Patterns': pattern_names,
            'Pattern_Count': len(result['patterns'])
        })

    df = pd.DataFrame(data)

    # Save to file
    timestamp = datetime.now(IST).strftime('%Y%m%d_%H%M%S')
    filename = f"/tmp/claude-0/-home-user-nsepcs/5a04e8a4-5af5-57a4-ac2f-d6f6a91f524d/scratchpad/pcs_results_{timestamp}.csv"

    df.to_csv(filename, index=False)
    print(f"✅ Results saved to: {filename}")

    return filename

def main():
    """Main execution"""
    print("=" * 60)
    print("🚀 NSE F&O PCS Scanner - Automated Daily Run")
    print("=" * 60)

    # Get Telegram credentials
    telegram_token, telegram_chat_id = get_telegram_credentials()
    has_telegram = telegram_token and telegram_chat_id

    # Run scan
    print(f"\n📍 Using {len(COMPLETE_NSE_FO_UNIVERSE)} F&O stocks")
    results = run_scan(COMPLETE_NSE_FO_UNIVERSE, DEFAULT_CONFIG)

    # Save results to CSV
    csv_file = save_results_to_csv(results)

    # Format message
    message = format_telegram_message(results, DEFAULT_CONFIG)

    # Display results
    print("\n" + "=" * 60)
    print("📊 SCAN RESULTS")
    print("=" * 60)
    print(message.replace('<b>', '').replace('</b>', '').replace('<i>', '').replace('</i>', ''))

    # Send to Telegram if credentials available
    if has_telegram:
        print("\n📤 Sending to Telegram...")
        success = send_to_telegram(message, telegram_token, telegram_chat_id)
        if success:
            print("✅ Message sent to Telegram successfully!")
        else:
            print("❌ Failed to send to Telegram")
    else:
        print("\n⚠️  Telegram credentials not configured")
        print("   Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to send results")

    print("\n" + "=" * 60)
    print("✅ Scan completed!")
    print("=" * 60)

    return len(results)

if __name__ == "__main__":
    main()
