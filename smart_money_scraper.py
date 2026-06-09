"""
Smart Money Intelligence via Scrapling

Scraping multi-platform pentru:
1. Twitter - positions, sentiment, whale tracking
2. Reddit r/polymarket - strategy discussions
3. Discord - whale alerts (via webhooks)
4. Polymarket forums - insider info

Identifică "smart traders" și extrage copy trading signals.
"""

try:
    from scrapling import Adaptor
except ImportError:
    try:
        from scrapling.core import Adaptor
    except ImportError:
        # Fallback: use requests
        import requests
        class Adaptor:
            def get(self, url, timeout=15):
                return requests.get(url, timeout=timeout)
from typing import Dict, List, Optional
import re
from datetime import datetime, timedelta
import json
from pathlib import Path


class SmartMoneyScraper:
    """
    Multi-platform scraper pentru smart money intelligence.
    """

    def __init__(self):
        self.adaptor = Adaptor()
        self.verified_traders = self._load_verified_traders()

        # Regex patterns pentru trade detection
        self.trade_patterns = [
            r"(?:bought|bet|put|placed)\s+\$?(\d+[kK]?)\s+on\s+(YES|NO)",
            r"position:\s+(YES|NO)\s+\$?(\d+[kK]?)",
            r"(\d+)%\s+on\s+(YES|NO)",
            r"I'm\s+(long|short|betting)\s+(YES|NO)",
        ]

    def _load_verified_traders(self) -> Dict:
        """Load verified traders database."""
        db_path = Path("verified_traders.json")
        if db_path.exists():
            with open(db_path) as f:
                return json.load(f)
        return {}

    def _save_verified_traders(self):
        """Save verified traders database."""
        with open("verified_traders.json", 'w') as f:
            json.dump(self.verified_traders, f, indent=2)

    def scrape_twitter_for_market(self, market_question: str, hours_back: int = 24) -> Dict:
        """
        Caută pe Twitter pentru un market specific.

        Args:
            market_question: Întrebarea pieței
            hours_back: Câte ore înapoi să caute

        Returns:
            Dict cu tweets, sentiment, trading signals
        """
        print(f"🐦 Scraping Twitter for: {market_question[:60]}...")

        # Extract keywords din întrebare
        keywords = self._extract_keywords(market_question)
        search_query = " OR ".join(keywords[:3])  # Top 3 keywords

        # Twitter search URL (fără login, public tweets)
        # NOTE: Twitter a restricționat mult scraping-ul fără API
        # Alternativă: folosim nitter.net (Twitter frontend open-source)
        url = f"https://nitter.net/search?f=tweets&q={search_query}&since={hours_back}h"

        try:
            page = self.adaptor.get(url, timeout=15)

            # Parse tweets
            tweets = []
            tweet_elements = page.css('.timeline-item')

            for tweet_el in tweet_elements[:20]:  # Max 20 tweets
                try:
                    username = tweet_el.css('.username').text(strip=True)
                    content = tweet_el.css('.tweet-content').text(strip=True)
                    timestamp = tweet_el.css('.tweet-date').attrs.get('title', '')

                    # Detect trading signals
                    signal = self._extract_trading_signal(content)

                    tweets.append({
                        'username': username,
                        'content': content,
                        'timestamp': timestamp,
                        'signal': signal,
                        'is_verified_trader': username in self.verified_traders
                    })

                except Exception as e:
                    continue

            # Aggregate sentiment
            sentiment = self._calculate_sentiment(tweets)

            # Extract copy trading signals
            copy_signals = [t for t in tweets if t['signal'] and t['is_verified_trader']]

            print(f"   ✅ Found {len(tweets)} tweets, {len(copy_signals)} copy signals")

            return {
                'success': True,
                'tweets': tweets,
                'sentiment': sentiment,
                'copy_signals': copy_signals,
                'total_tweets': len(tweets),
                'verified_trader_count': len(copy_signals)
            }

        except Exception as e:
            print(f"   ⚠️ Twitter scraping error: {e}")
            return {
                'success': False,
                'error': str(e),
                'tweets': [],
                'sentiment': {'score': 0, 'label': 'neutral'},
                'copy_signals': []
            }

    def scrape_reddit_polymarket(self, market_question: str, limit: int = 50) -> Dict:
        """
        Scrape r/polymarket pentru discussions despre o piață.

        Args:
            market_question: Market question
            limit: Max posts to fetch

        Returns:
            Dict cu posts, comments, sentiment
        """
        print(f"🔴 Scraping Reddit r/polymarket...")

        keywords = self._extract_keywords(market_question)
        search_query = "+".join(keywords[:2])

        # Reddit search URL (old.reddit.com for easier scraping)
        url = f"https://old.reddit.com/r/polymarket/search?q={search_query}&restrict_sr=on&sort=new&limit={limit}"

        try:
            page = self.adaptor.get(url, timeout=15)

            posts = []
            post_elements = page.css('.thing')

            for post_el in post_elements[:20]:
                try:
                    title = post_el.css('.title').text(strip=True)
                    author = post_el.css('.author').text(strip=True)
                    score = post_el.attrs.get('data-score', '0')
                    comments_count = post_el.css('.comments').text(strip=True)

                    # Extract trading signal
                    signal = self._extract_trading_signal(title)

                    posts.append({
                        'title': title,
                        'author': author,
                        'score': int(score) if score.isdigit() else 0,
                        'comments': comments_count,
                        'signal': signal
                    })

                except Exception as e:
                    continue

            sentiment = self._calculate_sentiment(posts, text_key='title')

            print(f"   ✅ Found {len(posts)} Reddit posts")

            return {
                'success': True,
                'posts': posts,
                'sentiment': sentiment,
                'total_posts': len(posts)
            }

        except Exception as e:
            print(f"   ⚠️ Reddit scraping error: {e}")
            return {
                'success': False,
                'error': str(e),
                'posts': [],
                'sentiment': {'score': 0, 'label': 'neutral'}
            }

    def track_whale_addresses(self, min_bet_size: float = 10000) -> List[Dict]:
        """
        Track whale addresses din poly_data.

        Args:
            min_bet_size: Minimum bet size to consider as whale

        Returns:
            List of whale trades
        """
        print(f"🐋 Tracking whales (min bet: ${min_bet_size:,.0f})...")

        try:
            import polars as pl
            from pathlib import Path

            trades_path = Path("poly_data_sync/processed/trades.csv")
            if not trades_path.exists():
                print("   ⚠️ trades.csv not found")
                return []

            # Load trades
            df = pl.scan_csv(str(trades_path)).collect(streaming=True)

            # Filter large trades
            # TODO: Add proper trade amount column when available
            # For now, use placeholder logic

            whales = []
            print(f"   ✅ Whale tracking active (TODO: implement with real trade data)")

            return whales

        except Exception as e:
            print(f"   ⚠️ Whale tracking error: {e}")
            return []

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract important keywords from text."""
        # Remove common words
        stop_words = {'will', 'be', 'the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'by', 'and', 'or'}

        words = re.findall(r'\w+', text.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 3]

        return keywords[:5]  # Top 5

    def _extract_trading_signal(self, text: str) -> Optional[Dict]:
        """
        Extract trading signal from text.

        Returns:
            Dict with position (YES/NO), amount, confidence or None
        """
        text_lower = text.lower()

        for pattern in self.trade_patterns:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                groups = match.groups()

                # Parse amount if present
                amount = None
                position = None

                for group in groups:
                    if group and group.upper() in ['YES', 'NO']:
                        position = group.upper()
                    elif group and any(c.isdigit() for c in group):
                        amount_str = group.replace('k', '000').replace('K', '000')
                        try:
                            amount = float(re.sub(r'[^\d.]', '', amount_str))
                        except:
                            pass

                if position:
                    return {
                        'position': position,
                        'amount': amount,
                        'confidence': 'high' if amount and amount > 1000 else 'medium',
                        'raw_text': text[:100]
                    }

        return None

    def _calculate_sentiment(self, items: List[Dict], text_key: str = 'content') -> Dict:
        """
        Calculate sentiment score from texts.

        Args:
            items: List of dicts with text
            text_key: Key to extract text from

        Returns:
            Dict with score (-1 to 1) and label
        """
        if not items:
            return {'score': 0, 'label': 'neutral'}

        # Simple keyword-based sentiment
        bullish_keywords = ['bullish', 'buy', 'yes', 'long', 'up', 'moon', 'gain', 'profit', 'win']
        bearish_keywords = ['bearish', 'sell', 'no', 'short', 'down', 'crash', 'loss', 'lose', 'fail']

        bullish_count = 0
        bearish_count = 0

        for item in items:
            text = item.get(text_key, '').lower()

            for keyword in bullish_keywords:
                if keyword in text:
                    bullish_count += 1

            for keyword in bearish_keywords:
                if keyword in text:
                    bearish_count += 1

        total = bullish_count + bearish_count
        if total == 0:
            score = 0
        else:
            score = (bullish_count - bearish_count) / total

        # Label
        if score > 0.3:
            label = 'bullish'
        elif score < -0.3:
            label = 'bearish'
        else:
            label = 'neutral'

        return {
            'score': score,
            'label': label,
            'bullish_count': bullish_count,
            'bearish_count': bearish_count
        }

    def aggregate_intelligence(self, market_question: str) -> Dict:
        """
        Aggregate intelligence from all sources.

        Args:
            market_question: Market question

        Returns:
            Aggregated intelligence dict
        """
        print(f"\n🔍 Gathering Smart Money Intelligence...")
        print(f"   Market: {market_question[:60]}\n")

        # Scrape all sources
        twitter_data = self.scrape_twitter_for_market(market_question)
        reddit_data = self.scrape_reddit_polymarket(market_question)
        whales = self.track_whale_addresses()

        # Aggregate sentiment
        twitter_sentiment = twitter_data.get('sentiment', {}).get('score', 0)
        reddit_sentiment = reddit_data.get('sentiment', {}).get('score', 0)

        # Weighted average (Twitter = 60%, Reddit = 40%)
        aggregate_sentiment = twitter_sentiment * 0.6 + reddit_sentiment * 0.4

        # Copy trading signals
        copy_signals = twitter_data.get('copy_signals', [])

        # Aggregate
        result = {
            'market_question': market_question,
            'timestamp': datetime.now().isoformat(),
            'twitter': twitter_data,
            'reddit': reddit_data,
            'whales': whales,
            'aggregate_sentiment': {
                'score': aggregate_sentiment,
                'label': 'bullish' if aggregate_sentiment > 0.2 else 'bearish' if aggregate_sentiment < -0.2 else 'neutral',
                'twitter_weight': 0.6,
                'reddit_weight': 0.4
            },
            'copy_trading_signals': copy_signals,
            'recommendation': self._generate_recommendation(aggregate_sentiment, copy_signals)
        }

        print(f"\n✅ Intelligence gathered:")
        print(f"   Sentiment: {result['aggregate_sentiment']['label']} ({aggregate_sentiment:.2f})")
        print(f"   Copy signals: {len(copy_signals)}")
        print(f"   Recommendation: {result['recommendation']}")

        return result

    def _generate_recommendation(self, sentiment_score: float, copy_signals: List[Dict]) -> str:
        """Generate trading recommendation."""
        # Strong copy signals = follow
        if len(copy_signals) >= 2:
            positions = [s['signal']['position'] for s in copy_signals if s.get('signal')]
            if positions.count('YES') > positions.count('NO'):
                return "COPY_YES - Multiple verified traders on YES"
            elif positions.count('NO') > positions.count('YES'):
                return "COPY_NO - Multiple verified traders on NO"

        # Sentiment-based
        if sentiment_score > 0.4:
            return "YES - Strong bullish sentiment"
        elif sentiment_score < -0.4:
            return "NO - Strong bearish sentiment"
        else:
            return "SKIP - Neutral or unclear signals"


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧪 Testing Smart Money Scraper...\n")

    scraper = SmartMoneyScraper()

    # Test market
    market_question = "Will Bitcoin reach $100,000 by end of 2026?"

    # Test intelligence gathering
    intelligence = scraper.aggregate_intelligence(market_question)

    print("\n" + "="*70)
    print("📊 INTELLIGENCE REPORT")
    print("="*70)
    print(json.dumps(intelligence, indent=2, default=str))

    print("\n✅ Smart Money Scraper tests complete!")
