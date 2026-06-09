"""
Crypto Chart Analyzer with AI Vision

Generates technical analysis charts and uses Claude Vision to analyze them.

Features:
- Candlestick charts with volume
- Technical indicators (RSI, MACD, Bollinger Bands)
- Support/Resistance detection
- Pattern recognition via Claude Vision
- Integration with CoinGecko data

Usage:
    from crypto_chart_analyzer import CryptoChartAnalyzer

    analyzer = CryptoChartAnalyzer()
    analysis = analyzer.analyze_crypto_market("bitcoin", "Will Bitcoin reach $100k?")
"""

import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except:
    pass

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta
from dotenv import load_dotenv
import requests
import base64

load_dotenv()

# Check for Anthropic availability
CLAUDE_AVAILABLE = False
CLAUDE_VISION_DISABLED = False  # Global flag to disable Vision after auth errors

try:
    from anthropic import Anthropic
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if api_key and len(api_key) > 10:
        anthropic_client = Anthropic(api_key=api_key)
        CLAUDE_AVAILABLE = True
except:
    pass

class CryptoChartAnalyzer:
    """
    Generates crypto charts and analyzes them with Claude Vision.
    """

    def __init__(self, chart_dir="./charts_temp/"):
        """
        Initialize chart analyzer.

        Args:
            chart_dir: Directory to save temporary chart images
        """
        self.chart_dir = chart_dir
        self.coingecko_api = "https://api.coingecko.com/api/v3"

        # Create charts directory
        os.makedirs(chart_dir, exist_ok=True)

        # Coin ID mapping (Polymarket question → CoinGecko ID)
        self.coin_mapping = {
            'bitcoin': 'bitcoin',
            'btc': 'bitcoin',
            'ethereum': 'ethereum',
            'eth': 'ethereum',
            'solana': 'solana',
            'sol': 'solana',
            'cardano': 'cardano',
            'ada': 'cardano',
            'xrp': 'ripple',
            'ripple': 'ripple',
            'dogecoin': 'dogecoin',
            'doge': 'dogecoin',
            'polkadot': 'polkadot',
            'dot': 'polkadot',
            'avalanche': 'avalanche-2',
            'avax': 'avalanche-2',
            'polygon': 'matic-network',
            'matic': 'matic-network'
        }

    def detect_crypto_from_question(self, question: str) -> str:
        """
        Detect cryptocurrency from market question.

        Args:
            question: Market question text

        Returns:
            CoinGecko coin ID or None
        """
        question_lower = question.lower()

        for keyword, coin_id in self.coin_mapping.items():
            if keyword in question_lower:
                return coin_id

        return None

    def fetch_ohlc_data(self, coin_id: str, days: int = 90) -> pd.DataFrame:
        """
        Fetch OHLC data from CoinGecko.

        Args:
            coin_id: CoinGecko coin ID
            days: Number of days of historical data

        Returns:
            DataFrame with OHLC data
        """
        try:
            url = f"{self.coingecko_api}/coins/{coin_id}/ohlc"
            params = {'vs_currency': 'usd', 'days': days}

            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if not data or not isinstance(data, list):
                return None

            # Convert to DataFrame
            df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)

            # Fetch volume data separately (CoinGecko OHLC doesn't include volume)
            market_chart_url = f"{self.coingecko_api}/coins/{coin_id}/market_chart"
            market_params = {'vs_currency': 'usd', 'days': days}
            market_response = requests.get(market_chart_url, params=market_params, timeout=10)
            market_data = market_response.json()

            if 'total_volumes' in market_data:
                volumes = pd.DataFrame(market_data['total_volumes'], columns=['timestamp', 'volume'])
                volumes['timestamp'] = pd.to_datetime(volumes['timestamp'], unit='ms')
                volumes.set_index('timestamp', inplace=True)

                # Resample to match OHLC frequency
                volumes = volumes.resample('1D').mean()
                df = df.join(volumes, how='left')
                df['volume'] = df['volume'].fillna(0)
            else:
                df['volume'] = 0

            return df

        except Exception as e:
            print(f"   ⚠️ Error fetching OHLC data: {e}")
            return None

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate technical indicators.

        Args:
            df: DataFrame with OHLC data

        Returns:
            DataFrame with added indicators
        """
        # RSI (Relative Strength Index)
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()

        # Bollinger Bands
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        bb_std = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
        df['bb_lower'] = df['bb_middle'] - (bb_std * 2)

        # Moving Averages
        df['ma_20'] = df['close'].rolling(window=20).mean()
        df['ma_50'] = df['close'].rolling(window=50).mean()

        return df

    def generate_chart(self, df: pd.DataFrame, coin_id: str, question: str) -> str:
        """
        Generate technical analysis chart.

        Args:
            df: DataFrame with OHLC and indicators
            coin_id: Coin identifier
            question: Market question for title

        Returns:
            Path to saved chart image
        """
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 10),
                                             gridspec_kw={'height_ratios': [3, 1, 1]})
        fig.patch.set_facecolor('#1a1a1a')

        # Candlestick chart
        ax1.set_facecolor('#2d2d2d')
        for idx, row in df.iterrows():
            color = '#00ff00' if row['close'] >= row['open'] else '#ff0000'
            ax1.plot([idx, idx], [row['low'], row['high']], color=color, linewidth=1)
            ax1.plot([idx, idx], [row['open'], row['close']], color=color, linewidth=4)

        # Bollinger Bands
        ax1.plot(df.index, df['bb_upper'], color='#888888', linestyle='--', linewidth=1, alpha=0.5)
        ax1.plot(df.index, df['bb_middle'], color='#888888', linestyle='-', linewidth=1, alpha=0.7)
        ax1.plot(df.index, df['bb_lower'], color='#888888', linestyle='--', linewidth=1, alpha=0.5)
        ax1.fill_between(df.index, df['bb_upper'], df['bb_lower'], alpha=0.1, color='gray')

        # Moving Averages
        ax1.plot(df.index, df['ma_20'], color='#ffaa00', linewidth=1.5, label='MA20', alpha=0.8)
        ax1.plot(df.index, df['ma_50'], color='#00aaff', linewidth=1.5, label='MA50', alpha=0.8)

        ax1.set_title(f"{coin_id.upper()} Technical Analysis\n{question[:80]}",
                      color='white', fontsize=12, pad=10)
        ax1.set_ylabel('Price (USD)', color='white')
        ax1.tick_params(colors='white')
        ax1.legend(loc='upper left', facecolor='#2d2d2d', edgecolor='white', labelcolor='white')
        ax1.grid(True, alpha=0.2, color='white')

        # RSI
        ax2.set_facecolor('#2d2d2d')
        ax2.plot(df.index, df['rsi'], color='#00ffff', linewidth=1.5)
        ax2.axhline(70, color='#ff0000', linestyle='--', linewidth=1, alpha=0.5)
        ax2.axhline(30, color='#00ff00', linestyle='--', linewidth=1, alpha=0.5)
        ax2.fill_between(df.index, 70, df['rsi'], where=(df['rsi'] >= 70),
                        color='red', alpha=0.2, interpolate=True)
        ax2.fill_between(df.index, 30, df['rsi'], where=(df['rsi'] <= 30),
                        color='green', alpha=0.2, interpolate=True)
        ax2.set_ylabel('RSI', color='white')
        ax2.set_ylim(0, 100)
        ax2.tick_params(colors='white')
        ax2.grid(True, alpha=0.2, color='white')

        # MACD
        ax3.set_facecolor('#2d2d2d')
        ax3.plot(df.index, df['macd'], color='#00ff00', linewidth=1.5, label='MACD')
        ax3.plot(df.index, df['macd_signal'], color='#ff0000', linewidth=1.5, label='Signal')
        ax3.bar(df.index, df['macd'] - df['macd_signal'], color='#888888', alpha=0.3)
        ax3.set_ylabel('MACD', color='white')
        ax3.tick_params(colors='white')
        ax3.legend(loc='upper left', facecolor='#2d2d2d', edgecolor='white', labelcolor='white')
        ax3.grid(True, alpha=0.2, color='white')
        ax3.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))

        plt.tight_layout()

        # Save chart
        chart_path = os.path.join(self.chart_dir, f"{coin_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        plt.savefig(chart_path, facecolor='#1a1a1a', dpi=150)
        plt.close()

        return chart_path

    def analyze_chart_with_claude(self, chart_path: str, question: str, current_price: float) -> dict:
        """
        Analyze chart using Claude Vision.

        Args:
            chart_path: Path to chart image
            question: Market question
            current_price: Current price

        Returns:
            Analysis dict with trend, patterns, recommendation
        """
        global CLAUDE_VISION_DISABLED

        if not CLAUDE_AVAILABLE or CLAUDE_VISION_DISABLED:
            return {
                'trend': 'unknown',
                'confidence': 0,
                'analysis': 'Claude Vision disabled (auth error or unavailable)',
                'patterns': [],
                'recommendation': 'neutral'
            }

        try:
            # Read and encode image
            with open(chart_path, 'rb') as f:
                image_data = base64.standard_b64encode(f.read()).decode('utf-8')

            # Claude Vision analysis
            prompt = f"""Analyze this cryptocurrency technical analysis chart for the market question: "{question}"

Current price: ${current_price:,.2f}

Please provide:
1. **Overall trend** (bullish/bearish/sideways)
2. **Key patterns** visible (head & shoulders, double top/bottom, triangles, wedges, etc.)
3. **Technical indicators** interpretation (RSI overbought/oversold, MACD crossover, Bollinger position)
4. **Support/Resistance levels** identified
5. **Momentum** assessment (strong/weak/neutral)
6. **Prediction confidence** (0-100%)
7. **Trading recommendation** (buy/sell/hold) with reasoning

Be specific about what you see in the chart. Focus on actionable insights."""

            response = anthropic_client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=1000,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": image_data
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }]
            )

            analysis_text = response.content[0].text

            # Parse analysis for structured data
            trend = 'neutral'
            if 'bullish' in analysis_text.lower():
                trend = 'bullish'
            elif 'bearish' in analysis_text.lower():
                trend = 'bearish'

            recommendation = 'hold'
            if 'buy' in analysis_text.lower() and 'not buy' not in analysis_text.lower():
                recommendation = 'buy'
            elif 'sell' in analysis_text.lower() and 'not sell' not in analysis_text.lower():
                recommendation = 'sell'

            # Extract confidence (look for percentage)
            import re
            confidence_match = re.search(r'confidence.*?(\d+)%', analysis_text.lower())
            confidence = int(confidence_match.group(1)) if confidence_match else 70

            return {
                'trend': trend,
                'confidence': confidence,
                'analysis': analysis_text,
                'patterns': [],  # Could parse patterns from text
                'recommendation': recommendation,
                'agent': 'Claude Vision'
            }

        except Exception as e:
            global CLAUDE_VISION_DISABLED
            error_str = str(e)

            # Disable Vision permanently if authentication error
            if '401' in error_str or 'authentication_error' in error_str or 'invalid x-api-key' in error_str:
                CLAUDE_VISION_DISABLED = True
                print(f"   ⚠️ Claude Vision auth error → DISABLED for session: {error_str[:100]}")
            else:
                print(f"   ⚠️ Claude Vision error: {error_str[:100]}")

            return {
                'trend': 'unknown',
                'confidence': 0,
                'analysis': f'Vision analysis error: {error_str[:100]}',
                'patterns': [],
                'recommendation': 'neutral'
            }

    def analyze_crypto_market(self, question: str, days: int = 90) -> dict:
        """
        Full crypto market analysis with chart generation and vision analysis.

        Args:
            question: Market question
            days: Days of historical data

        Returns:
            Complete analysis dict
        """
        print(f"\n📊 Crypto Chart Analysis...")

        # Detect coin
        coin_id = self.detect_crypto_from_question(question)
        if not coin_id:
            return {
                'available': False,
                'reason': 'No crypto detected in question'
            }

        print(f"   Detected coin: {coin_id}")

        # Fetch data
        print(f"   Fetching {days} days of OHLC data...")
        df = self.fetch_ohlc_data(coin_id, days)

        if df is None or len(df) < 20:
            return {
                'available': False,
                'reason': 'Insufficient data'
            }

        print(f"   Got {len(df)} data points")

        # Calculate indicators
        print(f"   Calculating technical indicators...")
        df = self.calculate_indicators(df)

        # Generate chart
        print(f"   Generating chart...")
        current_price = df['close'].iloc[-1]
        chart_path = self.generate_chart(df, coin_id, question)
        print(f"   Chart saved: {chart_path}")

        # Analyze with Claude Vision
        print(f"   Analyzing with Claude Vision...")
        vision_analysis = self.analyze_chart_with_claude(chart_path, question, current_price)

        print(f"   ✅ Vision analysis complete")
        print(f"      Trend: {vision_analysis['trend']}")
        print(f"      Confidence: {vision_analysis['confidence']}%")
        print(f"      Recommendation: {vision_analysis['recommendation']}")

        return {
            'available': True,
            'coin_id': coin_id,
            'current_price': current_price,
            'chart_path': chart_path,
            'data_points': len(df),
            'vision_analysis': vision_analysis,
            'technical_data': {
                'rsi': df['rsi'].iloc[-1],
                'macd': df['macd'].iloc[-1],
                'macd_signal': df['macd_signal'].iloc[-1],
                'price_vs_ma20': ((current_price - df['ma_20'].iloc[-1]) / df['ma_20'].iloc[-1]) * 100,
                'price_vs_ma50': ((current_price - df['ma_50'].iloc[-1]) / df['ma_50'].iloc[-1]) * 100
            }
        }


def test_chart_analyzer():
    """Test crypto chart analyzer"""
    print("\n" + "="*70)
    print("TESTING CRYPTO CHART ANALYZER")
    print("="*70)

    analyzer = CryptoChartAnalyzer()

    test_question = "Will Bitcoin reach $100,000 by June 2026?"

    result = analyzer.analyze_crypto_market(test_question, days=90)

    if result['available']:
        print(f"\n✅ Analysis complete")
        print(f"   Coin: {result['coin_id']}")
        print(f"   Current price: ${result['current_price']:,.2f}")
        print(f"   Chart: {result['chart_path']}")
        print(f"\n📊 Technical Data:")
        print(f"   RSI: {result['technical_data']['rsi']:.1f}")
        print(f"   MACD: {result['technical_data']['macd']:.2f}")
        print(f"   Price vs MA20: {result['technical_data']['price_vs_ma20']:+.2f}%")
        print(f"   Price vs MA50: {result['technical_data']['price_vs_ma50']:+.2f}%")
        print(f"\n🤖 Claude Vision Analysis:")
        print(f"   Trend: {result['vision_analysis']['trend']}")
        print(f"   Confidence: {result['vision_analysis']['confidence']}%")
        print(f"   Recommendation: {result['vision_analysis']['recommendation']}")
        print(f"\n   Full analysis:")
        print(f"   {result['vision_analysis']['analysis'][:300]}...")
    else:
        print(f"\n❌ Analysis failed: {result['reason']}")

    print("\n" + "="*70)


if __name__ == "__main__":
    test_chart_analyzer()
