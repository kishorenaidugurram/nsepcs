#!/usr/bin/env python3
"""
Simplified NSE F&O Stock Scanner - Runs analysis and sends results
"""
import os
import sys
import json
from datetime import datetime, timedelta
import pytz
import pandas as pd
import numpy as np
import yfinance as yf
import requests
from typing import List, Dict, Optional

# Constants
COMPLETE_NSE_FO_UNIVERSE = [
    '360ONE.NS', 'ABB.NS', 'APLAPOLLO.NS', 'AUBANK.NS', 'ADANIENSOL.NS',
    'ADANIENT.NS', 'ADANIGREEN.NS', 'ADANIPORTS.NS', 'ABCAPITAL.NS', 'ALKEM.NS',
    'AMBER.NS', 'AMBUJACEM.NS', 'ANGELONE.NS', 'APOLLOHOSP.NS', 'ASHOKLEY.NS',
    'ASIANPAINT.NS', 'ASTRAL.NS', 'AUROPHARMA.NS', 'DMART.NS', 'AXISBANK.NS',
    'BAJAJ-AUTO.NS', 'BAJFINANCE.NS', 'BAJAJFINSV.NS', 'BAJAJHLDNG.NS', 'BANDHANBNK.NS',
    'BANKBARODA.NS', 'BANKINDIA.NS', 'BHARATFORG.NS', 'BHEL.NS', 'BPCL.NS',
    'BHARTIARTL.NS', 'BIOCON.NS', 'BLUESTARCO.NS', 'BOSCHLTD.NS', 'BRITANNIA.NS',
    'CANBK.NS', 'CDSL.NS', 'CHOLAFIN.NS', 'CIPLA.NS', 'COALINDIA.NS',
    'COFORGE.NS', 'COLPAL.NS', 'CAMS.NS', 'CONCOR.NS', 'CROMPTON.NS',
    'CUMMINSIND.NS', 'DLF.NS', 'DABUR.NS', 'DALBHARAT.NS', 'DELHIVERY.NS',
]


class SimpleTelegramSender:
    """Send messages to Telegram"""

    def __init__(self, token: str, chat_id: str):
        self.token = token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{token}"

    def send_message(self, message: str, parse_mode: str = "HTML") -> bool:
        try:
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


class SimpleScanner:
    """Simplified scanner using basic technical analysis"""

    def __init__(self):
        self.ist = pytz.timezone('Asia/Kolkata')

    def get_stock_data(self, symbol: str, period: str = "3mo") -> Optional[pd.DataFrame]:
        """Fetch stock data"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval="1d")
            if len(data) < 20:
                return None
            return data
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            return None

    def calculate_simple_indicators(self, data: pd.DataFrame) -> Dict:
        """Calculate simple technical indicators"""
        try:
            close = data['Close'].values
            volume = data['Volume'].values

            # RSI calculation
            delta = np.diff(close)
            gain = np.where(delta > 0, delta, 0)
            loss = np.where(delta < 0, -delta, 0)
            avg_gain = np.mean(gain[-14:]) if len(gain) >= 14 else np.mean(gain)
            avg_loss = np.mean(loss[-14:]) if len(loss) >= 14 else np.mean(loss)
            rs = avg_gain / avg_loss if avg_loss != 0 else 0
            rsi = 100 - (100 / (1 + rs))

            # Volume ratio
            current_volume = volume[-1]
            avg_volume = np.mean(volume[-20:-1])
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 0

            # Moving averages
            sma_20 = np.mean(close[-20:]) if len(close) >= 20 else np.mean(close)
            sma_50 = np.mean(close[-50:]) if len(close) >= 50 else np.mean(close)
            current_price = close[-1]

            # Trend
            trend = "UPTREND" if current_price > sma_20 > sma_50 else "NEUTRAL" if current_price > sma_20 else "DOWNTREND"

            # Price change
            price_change_5d = ((close[-1] - close[-5]) / close[-5] * 100) if len(close) >= 5 else 0
            price_change_20d = ((close[-1] - close[-20]) / close[-20] * 100) if len(close) >= 20 else 0

            # Volatility (simple std dev)
            returns = np.diff(close) / close[:-1]
            volatility = np.std(returns[-20:]) * 100 if len(returns) >= 20 else np.std(returns) * 100

            return {
                'rsi': rsi,
                'volume_ratio': volume_ratio,
                'current_price': current_price,
                'sma_20': sma_20,
                'sma_50': sma_50,
                'trend': trend,
                'price_change_5d': price_change_5d,
                'price_change_20d': price_change_20d,
                'volatility': volatility,
                'current_volume': current_volume,
                'avg_volume': avg_volume
            }
        except Exception as e:
            return None

    def filter_stocks(self, results: List[Dict]) -> List[Dict]:
        """Filter stocks based on criteria"""
        filtered = []

        for result in results:
            if result is None:
                continue

            # Criteria
            rsi = result.get('rsi', 0)
            volume_ratio = result.get('volume_ratio', 0)
            trend = result.get('trend', '')
            price_change_5d = result.get('price_change_5d', 0)

            # Stock quality score
            score = 0

            # RSI score (40-70 is good for PCS)
            if 40 <= rsi <= 70:
                score += 25
            elif 35 <= rsi <= 75:
                score += 15

            # Volume score
            if volume_ratio >= 1.5:
                score += 20
            elif volume_ratio >= 1.0:
                score += 10

            # Trend score
            if trend == "UPTREND":
                score += 30
            elif trend == "NEUTRAL":
                score += 10

            # Price momentum
            if 0 <= price_change_5d <= 5:
                score += 15
            elif price_change_5d > 0:
                score += 5

            # Only include stocks with reasonable score
            if score >= 50:
                result['quality_score'] = score
                filtered.append(result)

        return sorted(filtered, key=lambda x: x['quality_score'], reverse=True)

    def run_scan(self, symbols: List[str]) -> List[Dict]:
        """Run the scan"""
        print(f"🔍 Scanning {len(symbols)} stocks...")
        print(f"⏰ Time: {datetime.now(self.ist).strftime('%Y-%m-%d %H:%M:%S IST')}\n")

        results = []

        for i, symbol in enumerate(symbols, 1):
            clean_symbol = symbol.replace('.NS', '').replace('^', '')
            print(f"[{i}/{len(symbols)}] {clean_symbol:12}", end=' ')

            try:
                data = self.get_stock_data(symbol)
                if data is None:
                    print("❌ (no data)")
                    continue

                indicators = self.calculate_simple_indicators(data)
                if indicators is None:
                    print("❌ (error)")
                    continue

                indicators['symbol'] = clean_symbol
                results.append(indicators)
                print(f"✅")

            except Exception as e:
                print(f"❌ ({str(e)[:20]})")
                continue

        # Filter and sort
        filtered = self.filter_stocks(results)

        print(f"\n✨ Found {len(filtered)} qualifying stocks\n")
        return filtered

    def format_message(self, results: List[Dict]) -> str:
        """Format results as message"""
        ist = self.ist
        current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M IST')

        if not results:
            return f"📊 <b>NSE F&O Scanner</b>\n⏰ {current_time}\n\n❌ No qualifying stocks found."

        message = f"📊 <b>NSE F&O Scanner Results</b>\n"
        message += f"⏰ {current_time}\n\n"
        message += f"✨ Found <b>{len(results)}</b> qualifying stocks\n\n"

        # Display top 10 stocks
        for i, stock in enumerate(results[:10], 1):
            score = stock.get('quality_score', 0)
            rsi = stock.get('rsi', 0)
            volume = stock.get('volume_ratio', 0)
            price = stock.get('current_price', 0)
            change = stock.get('price_change_5d', 0)
            trend = stock.get('trend', 'NEUTRAL')

            trend_emoji = "📈" if trend == "UPTREND" else "➡️" if trend == "NEUTRAL" else "📉"

            message += f"{i}. <b>{stock['symbol']}</b> {trend_emoji}\n"
            message += f"   Score: {score:.0f} | RSI: {rsi:.1f} | Vol: {volume:.1f}x\n"
            message += f"   Price: ₹{price:.2f} | 5D: {change:+.2f}%\n\n"

        # Summary stats
        avg_score = np.mean([s.get('quality_score', 0) for s in results])
        avg_rsi = np.mean([s.get('rsi', 0) for s in results])
        avg_volume = np.mean([s.get('volume_ratio', 0) for s in results])

        message += f"📊 <b>Summary:</b>\n"
        message += f"   Avg Score: {avg_score:.0f}\n"
        message += f"   Avg RSI: {avg_rsi:.1f}\n"
        message += f"   Avg Volume: {avg_volume:.1f}x\n"

        return message


def main():
    """Main function"""

    telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
    telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

    demo_mode = not (telegram_token and telegram_chat_id)

    if demo_mode:
        print("⚠️  Running in DEMO MODE (no Telegram credentials)")
        print("   Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to send to Telegram\n")

    # Run scan
    scanner = SimpleScanner()
    results = scanner.run_scan(COMPLETE_NSE_FO_UNIVERSE[:30])  # Scan first 30 stocks

    # Format message
    message = scanner.format_message(results)

    # Send or display
    if demo_mode:
        print("📋 Message Preview:")
        print("=" * 70)
        display_msg = message.replace('<b>', '').replace('</b>', '')
        print(display_msg)
        print("=" * 70)
    else:
        print("📱 Sending to Telegram...", end=' ')
        sender = SimpleTelegramSender(telegram_token, telegram_chat_id)
        success = sender.send_message(message)

        if success:
            print("✅ Sent!")
        else:
            print("❌ Failed!")
            print("\nMessage preview:")
            print("=" * 70)
            display_msg = message.replace('<b>', '').replace('</b>', '')
            print(display_msg)
            print("=" * 70)

    # Save results to file
    output_dir = "/tmp/claude-0/-home-user-nsepcs/cdb23b8f-0b9d-531c-8a1f-8c608a96dbc0/scratchpad"
    os.makedirs(output_dir, exist_ok=True)

    results_file = f"{output_dir}/scan_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    json_data = []
    for r in results:
        json_data.append({
            'symbol': r['symbol'],
            'quality_score': float(r.get('quality_score', 0)),
            'rsi': float(r.get('rsi', 0)),
            'volume_ratio': float(r.get('volume_ratio', 0)),
            'current_price': float(r.get('current_price', 0)),
            'trend': r.get('trend', ''),
            'price_change_5d': float(r.get('price_change_5d', 0))
        })

    with open(results_file, 'w') as f:
        json.dump(json_data, f, indent=2)

    print(f"\n💾 Results saved to: {results_file}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
