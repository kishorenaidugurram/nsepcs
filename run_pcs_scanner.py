#!/usr/bin/env python3
"""
Standalone PCS Scanner Runner - Sends filtered stocks to Telegram
Requires: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID environment variables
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

# Import from streamlit app (remove streamlit-specific parts)
sys.path.insert(0, '/home/user/nsepcs')

def send_to_telegram(message, telegram_token=None, telegram_chat_id=None):
    """Send message to Telegram"""
    if not telegram_token or not telegram_chat_id:
        telegram_token = os.environ.get('TELEGRAM_BOT_TOKEN')
        telegram_chat_id = os.environ.get('TELEGRAM_CHAT_ID')

    if not telegram_token or not telegram_chat_id:
        print("⚠️  Telegram credentials not configured:")
        print(f"   - TELEGRAM_BOT_TOKEN: {'✓' if telegram_token else '✗ NOT SET'}")
        print(f"   - TELEGRAM_CHAT_ID: {'✓' if telegram_chat_id else '✗ NOT SET'}")
        print("\nTo enable Telegram notifications, set these environment variables:")
        print("  export TELEGRAM_BOT_TOKEN='your_bot_token'")
        print("  export TELEGRAM_CHAT_ID='your_chat_id'")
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
            print("✅ Message sent to Telegram")
            return True
        else:
            print(f"❌ Telegram error: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Telegram send failed: {e}")
        return False

def run_pcs_analysis(min_pcs_suitability=70, min_strength=75, limit=10):
    """
    Run PCS analysis on NSE stocks

    Args:
        min_pcs_suitability: Minimum PCS suitability score (0-100)
        min_strength: Minimum pattern strength (0-100)
        limit: Maximum number of stocks to return
    """
    print(f"\n{'='*60}")
    print(f"🚀 PCS SCANNER - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    try:
        # Import the scanner class from streamlit app
        from streamlit_app import ProfessionalPCSScanner

        # Initialize scanner
        scanner = ProfessionalPCSScanner()

        # Stock universe from README
        stocks_to_scan = [
            # Tier 1 - Ultra High Liquidity
            'NIFTY', 'BANKNIFTY', 'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'SBIN', 'LT', 'ITC',
            # Tier 2 - High Liquidity
            'KOTAKBANK', 'AXISBANK', 'HCLTECH', 'WIPRO', 'MARUTI', 'ASIANPAINT', 'BHARTIARTL', 'SUNPHARMA', 'TATAMOTORS', 'ADANIENT',
            # Tier 3 - Medium Liquidity
            'BAJFINANCE', 'BAJAJFINSV', 'INDUSINDBK', 'TECHM', 'TITAN', 'NESTLEIND',
            'ULTRACEMCO', 'POWERGRID', 'NTPC', 'ONGC', 'COALINDIA', 'JSWSTEEL', 'TATASTEEL', 'HINDALCO'
        ]

        print(f"\n📊 Scanning {len(stocks_to_scan)} stocks...")
        print(f"   Filters: Min PCS Suitability={min_pcs_suitability}%, Min Strength={min_strength}%")

        results = []

        for idx, symbol in enumerate(stocks_to_scan, 1):
            try:
                print(f"\r   [{idx:2d}/{len(stocks_to_scan)}] Analyzing {symbol:12s}...", end='', flush=True)

                # Fetch data
                data = scanner.get_stock_data(symbol, period="3mo")
                if data is None or len(data) == 0:
                    continue

                # Detect patterns
                patterns = scanner.detect_patterns(data, symbol, {})

                if patterns:
                    # Get best pattern
                    best_pattern = max(patterns, key=lambda p: p.get('pcs_suitability', 0))
                    pcs_fit = best_pattern.get('pcs_suitability', 0)
                    strength = best_pattern.get('strength', 0)

                    # Apply filters
                    if pcs_fit >= min_pcs_suitability or strength >= min_strength:
                        results.append({
                            'symbol': symbol,
                            'pcs_suitability': pcs_fit,
                            'strength': strength,
                            'pattern_type': best_pattern.get('type', 'Unknown'),
                            'confidence': best_pattern.get('confidence', 'LOW'),
                            'current_price': data['Close'].iloc[-1],
                            'rsi': data['RSI'].iloc[-1] if 'RSI' in data else 0,
                            'pattern_description': best_pattern.get('description', '')
                        })
            except Exception as e:
                continue

        print("\r" + " "*60 + "\r", end='')

        # Sort by PCS suitability
        results.sort(key=lambda x: x['pcs_suitability'], reverse=True)
        results = results[:limit]

        return results

    except Exception as e:
        print(f"\n❌ Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return []

def format_telegram_message(results):
    """Format results for Telegram"""
    if not results:
        return "❌ <b>No stocks met the filter criteria today.</b>"

    timestamp = datetime.now().strftime('%d %b %Y %H:%M:%S')

    message = f"""
<b>🎯 PCS SCANNER RESULTS - {timestamp}</b>
<i>Stocks meeting filter criteria</i>

"""

    for idx, stock in enumerate(results, 1):
        message += f"""<b>{idx}. {stock['symbol']}</b>
   📊 PCS Fit: {stock['pcs_suitability']:.0f}% | Strength: {stock['strength']:.0f}%
   💰 Price: ₹{stock['current_price']:.2f}
   📈 Pattern: {stock['pattern_type']} ({stock['confidence']})

"""

    message += f"\n<i>Total: {len(results)} stock(s) | Filter: PCS ≥70%, Strength ≥75%</i>"
    return message

def main():
    """Main execution"""

    # Configuration
    min_pcs_suitability = int(os.environ.get('MIN_PCS_SUITABILITY', '70'))
    min_strength = int(os.environ.get('MIN_STRENGTH', '75'))
    limit = int(os.environ.get('MAX_STOCKS', '10'))

    print(f"\n📋 Configuration:")
    print(f"   Min PCS Suitability: {min_pcs_suitability}%")
    print(f"   Min Strength: {min_strength}%")
    print(f"   Max Results: {limit}")

    # Run analysis
    results = run_pcs_analysis(
        min_pcs_suitability=min_pcs_suitability,
        min_strength=min_strength,
        limit=limit
    )

    # Display results
    print(f"\n{'='*60}")
    if results:
        print(f"✅ Found {len(results)} stocks meeting criteria:\n")
        for idx, stock in enumerate(results, 1):
            print(f"{idx}. {stock['symbol']}")
            print(f"   PCS Suitability: {stock['pcs_suitability']:.0f}%")
            print(f"   Pattern Strength: {stock['strength']:.0f}%")
            print(f"   Current Price: ₹{stock['current_price']:.2f}")
            print(f"   Pattern: {stock['pattern_type']} ({stock['confidence']})")
            print()
    else:
        print("No stocks met the filter criteria")

    # Format and send to Telegram
    message = format_telegram_message(results)
    print(f"\n📤 Telegram Message Preview:")
    print(f"{'-'*60}")
    # Simple print version for preview
    print(message.replace('<b>', '').replace('</b>', '').replace('<i>', '').replace('</i>', '').replace('<br>', '\n'))
    print(f"{'-'*60}\n")

    # Send to Telegram
    send_to_telegram(message)

    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
