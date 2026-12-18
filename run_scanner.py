#!/usr/bin/env python3
"""
Standalone NSE F&O PCS Scanner - Runs analysis and sends results to Telegram
"""
import os
import sys
import json
from datetime import datetime
import pytz
import pandas as pd
import numpy as np
from typing import List, Dict, Optional

# Add current directory to path to import streamlit_app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from streamlit_app import ProfessionalPCSScanner, COMPLETE_NSE_FO_UNIVERSE


class TelegramSender:
    """Send messages to Telegram"""

    def __init__(self, token: str, chat_id: str):
        """Initialize with Telegram bot token and chat ID"""
        self.token = token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{token}"

    def send_message(self, message: str, parse_mode: str = "HTML") -> bool:
        """Send a message to Telegram"""
        try:
            import requests
            url = f"{self.api_url}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": parse_mode
            }
            response = requests.post(url, data=data, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"Error sending Telegram message: {e}")
            return False

    def send_document(self, file_data: bytes, filename: str, caption: str = "") -> bool:
        """Send a file to Telegram"""
        try:
            import requests
            url = f"{self.api_url}/sendDocument"
            files = {"document": (filename, file_data)}
            data = {"chat_id": self.chat_id, "caption": caption}
            response = requests.post(url, files=files, data=data, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"Error sending Telegram document: {e}")
            return False


class StandaloneScanner:
    """Standalone scanner without Streamlit UI"""

    def __init__(self):
        self.scanner = ProfessionalPCSScanner()
        self.ist = pytz.timezone('Asia/Kolkata')

    def get_default_config(self) -> Dict:
        """Get default filter configuration"""
        return {
            'stocks_to_scan': COMPLETE_NSE_FO_UNIVERSE[:50],  # Top 50 stocks
            'rsi_min': 40,
            'rsi_max': 75,
            'adx_min': 15,
            'ma_support': True,
            'ma_type': 'SMA',
            'ma_tolerance': 3,
            'min_volume_ratio': 1.0,
            'volume_breakout_ratio': 2.0,
            'lookback_days': 20,
            'pattern_strength_min': 65,
            'pattern_filters': {},
            'show_news': False
        }

    def run_scan(self, config: Dict) -> List[Dict]:
        """Run the scanner and return results"""
        results = []
        total_stocks = len(config['stocks_to_scan'])

        print(f"🔍 Starting scan of {total_stocks} stocks...")
        print(f"⏰ Time: {datetime.now(self.ist).strftime('%Y-%m-%d %H:%M:%S IST')}")

        for i, symbol in enumerate(config['stocks_to_scan'], 1):
            clean_symbol = symbol.replace('.NS', '').replace('^', '')
            print(f"[{i}/{total_stocks}] Analyzing {clean_symbol}...", end=' ')

            try:
                # Get stock data
                data = self.scanner.get_stock_data(symbol, period="3mo")
                if data is None or len(data) < 20:
                    print("⏭️ (insufficient data)")
                    continue

                # Check volume
                volume_ok, volume_ratio, _ = self.scanner.check_volume_criteria(
                    data, config['min_volume_ratio']
                )
                if not volume_ok:
                    print("⏭️ (low volume)")
                    continue

                # Get current metrics
                current_price = data['Close'].iloc[-1]
                current_rsi = data['RSI'].iloc[-1]
                current_adx = data['ADX'].iloc[-1]

                # Check RSI filter
                if not (config['rsi_min'] <= current_rsi <= config['rsi_max']):
                    print("⏭️ (RSI out of range)")
                    continue

                # Check ADX filter
                if current_adx < config['adx_min']:
                    print("⏭️ (weak trend)")
                    continue

                # Try to detect patterns
                try:
                    patterns = self.scanner.detect_patterns(data, symbol, config)
                    if patterns:
                        # Sort by strength
                        patterns.sort(key=lambda x: x.get('strength', 0), reverse=True)

                        # Create result
                        result = {
                            'symbol': clean_symbol,
                            'current_price': current_price,
                            'volume_ratio': volume_ratio,
                            'rsi': current_rsi,
                            'adx': current_adx,
                            'patterns': patterns,
                            'pattern_count': len(patterns),
                            'max_strength': patterns[0]['strength'] if patterns else 0
                        }
                        results.append(result)

                        strength = result['max_strength']
                        confidence = 'HIGH' if strength >= 85 else 'MEDIUM' if strength >= 70 else 'LOW'
                        print(f"✅ Found ({confidence} - {strength:.0f}%)")
                    else:
                        print("⏭️ (no patterns)")
                except Exception as e:
                    print(f"⏭️ (pattern error)")

            except Exception as e:
                print(f"❌ (error: {str(e)[:20]})")
                continue

        # Sort results by max strength
        results.sort(key=lambda x: x['max_strength'], reverse=True)

        print(f"\n✨ Scan complete! Found {len(results)} stocks with patterns.")
        return results

    def format_telegram_message(self, results: List[Dict]) -> str:
        """Format results as Telegram message"""
        if not results:
            return "📊 <b>NSE F&O Scanner</b>\n\n❌ No stocks found matching criteria today."

        ist = pytz.timezone('Asia/Kolkata')
        current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M IST')

        message = f"📊 <b>NSE F&O PCS Scanner Results</b>\n"
        message += f"⏰ {current_time}\n\n"
        message += f"✨ Found <b>{len(results)}</b> stocks\n\n"

        # Group by confidence level
        high_conf = [r for r in results if r['max_strength'] >= 85]
        med_conf = [r for r in results if 70 <= r['max_strength'] < 85]
        low_conf = [r for r in results if r['max_strength'] < 70]

        # HIGH confidence
        if high_conf:
            message += "<b>🟢 HIGH Confidence (85%+):</b>\n"
            for result in high_conf[:5]:  # Limit to top 5
                patterns_str = ', '.join([p['type'][:15] for p in result['patterns'][:2]])
                message += f"  • <b>{result['symbol']}</b> - {result['max_strength']:.0f}% | "
                message += f"₹{result['current_price']:.2f} | Vol: {result['volume_ratio']:.1f}x\n"
                message += f"    Patterns: {patterns_str}\n"
            message += "\n"

        # MEDIUM confidence
        if med_conf:
            message += "<b>🟡 MEDIUM Confidence (70-85%):</b>\n"
            for result in med_conf[:5]:  # Limit to top 5
                patterns_str = ', '.join([p['type'][:15] for p in result['patterns'][:2]])
                message += f"  • <b>{result['symbol']}</b> - {result['max_strength']:.0f}% | "
                message += f"₹{result['current_price']:.2f} | Vol: {result['volume_ratio']:.1f}x\n"
            message += "\n"

        # Summary stats
        avg_strength = np.mean([r['max_strength'] for r in results])
        avg_volume = np.mean([r['volume_ratio'] for r in results])

        message += "<b>📈 Summary:</b>\n"
        message += f"  • Avg Strength: {avg_strength:.1f}%\n"
        message += f"  • Avg Volume: {avg_volume:.1f}x\n"
        message += f"  • Date: {current_time}\n\n"

        message += "🔗 <i>Visit the app for detailed analysis</i>"

        return message


def main():
    """Main execution function"""

    # Get Telegram credentials from environment
    telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
    telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

    demo_mode = not (telegram_token and telegram_chat_id)

    if demo_mode:
        print("⚠️  Telegram credentials not set - Running in demo mode")
        print("   To enable Telegram sending, set:")
        print("   - TELEGRAM_BOT_TOKEN")
        print("   - TELEGRAM_CHAT_ID")
        print()

    # Initialize components
    scanner = StandaloneScanner()
    telegram = TelegramSender(telegram_token, telegram_chat_id) if telegram_token else None

    # Get configuration and run scan
    config = scanner.get_default_config()
    results = scanner.run_scan(config)

    # Prepare message
    if results:
        print(f"\n📱 Preparing to send {len(results)} stocks to Telegram...")
        message = scanner.format_telegram_message(results)

        # Send to Telegram
        success = False
        if not demo_mode and telegram:
            print("Sending message...", end=' ')
            success = telegram.send_message(message)
        elif demo_mode:
            print("📋 Message preview (demo mode):")
            print("-" * 60)
            # Convert HTML to plain text for display
            display_message = message.replace('<b>', '').replace('</b>', '').replace('<i>', '').replace('</i>', '')
            print(display_message)
            print("-" * 60)
            success = True
        else:
            print("Sending message...", end=' ')
            success = False

        if success:
            print("✅ Message sent!")

            # Also save results to file for reference
            results_file = f"/tmp/claude-0/-home-user-nsepcs/cdb23b8f-0b9d-531c-8a1f-8c608a96dbc0/scratchpad/scan_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            os.makedirs(os.path.dirname(results_file), exist_ok=True)

            # Prepare JSON-serializable results
            json_results = []
            for result in results:
                json_results.append({
                    'symbol': result['symbol'],
                    'current_price': float(result['current_price']),
                    'volume_ratio': float(result['volume_ratio']),
                    'rsi': float(result['rsi']),
                    'adx': float(result['adx']),
                    'max_strength': float(result['max_strength']),
                    'patterns': [
                        {
                            'type': p.get('type', ''),
                            'strength': float(p.get('strength', 0)),
                            'confidence': p.get('confidence', '')
                        } for p in result['patterns']
                    ]
                })

            with open(results_file, 'w') as f:
                json.dump(json_results, f, indent=2)

            print(f"📄 Results saved to: {results_file}")

            return 0
        else:
            print("❌ Failed to send message")
            return 1
    else:
        print("\n⚠️ No stocks found matching criteria")
        message = "📊 <b>NSE F&O Scanner</b>\n\n❌ No stocks found matching criteria today."

        success = False
        if not demo_mode and telegram:
            success = telegram.send_message(message)
        elif demo_mode:
            print(message.replace('<b>', '').replace('</b>', ''))
            success = True

        if success:
            print("✅ Notification sent!")
            return 0
        else:
            print("❌ Failed to send notification")
            return 1


if __name__ == "__main__":
    sys.exit(main())
