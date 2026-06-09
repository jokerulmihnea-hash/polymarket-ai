"""
Manifold Markets API Integration
100,000+ markets - FREE API, no auth needed!

Alternative data source pentru cross-platform intelligence.
"""

import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time


class ManifoldMarketsAPI:
    """
    Manifold Markets API client.
    API gratuit, 100k+ markets, no authentication needed!
    """

    def __init__(self):
        self.base_url = "https://api.manifold.markets/v0"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'PolymarketAI/3.0 (Learning Bot)'
        })

    def search_markets(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Search markets by query.

        Args:
            query: Search term
            limit: Max results

        Returns:
            List of market dicts
        """
        url = f"{self.base_url}/search-markets"
        params = {
            'term': query,
            'limit': limit,
            'filter': 'all',  # open, closed, resolved, all
            'sort': 'liquidity'  # liquidity, created-time, close-time, resolve-time, 24-hour-volume
        }

        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            markets = response.json()

            print(f"   OK Manifold: {len(markets)} markets found")
            return markets

        except Exception as e:
            print(f"   WARNING Manifold search error: {e}")
            return []

    def get_resolved_markets(self, limit: int = 100, before: Optional[str] = None) -> List[Dict]:
        """
        Get recently resolved markets for learning.

        Args:
            limit: Max results (max 1000 per request)
            before: Market ID to paginate before

        Returns:
            List of resolved market dicts
        """
        url = f"{self.base_url}/markets"
        params = {
            'limit': min(limit, 1000),
            'filter': 'resolved',
            'sort': 'resolve-time'
        }

        if before:
            params['before'] = before

        try:
            response = self.session.get(url, params=params, timeout=15)
            response.raise_for_status()
            markets = response.json()

            print(f"   OK Manifold: {len(markets)} resolved markets")
            return markets

        except Exception as e:
            print(f"   WARNING Manifold resolved markets error: {e}")
            return []

    def get_market_details(self, market_id: str) -> Optional[Dict]:
        """
        Get detailed market info.

        Args:
            market_id: Market slug or ID

        Returns:
            Market dict or None
        """
        url = f"{self.base_url}/market/{market_id}"

        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            return response.json()

        except Exception as e:
            print(f"   WARNING Manifold market details error: {e}")
            return None

    def convert_to_polymarket_format(self, manifold_market: Dict) -> Dict:
        """
        Convert Manifold market to Polymarket-like format for training.

        Args:
            manifold_market: Manifold market dict

        Returns:
            Dict in Polymarket format
        """
        # Extract key fields
        question = manifold_market.get('question', 'Unknown')
        outcome_type = manifold_market.get('outcomeType', 'BINARY')
        resolution = manifold_market.get('resolution', None)
        close_time = manifold_market.get('closeTime')
        resolve_time = manifold_market.get('resolutionTime')
        volume = manifold_market.get('volume', 0)
        prob = manifold_market.get('probability', 0.5)

        # Convert resolution to YES/NO
        outcome = None
        if resolution == 'YES':
            outcome = 'YES'
        elif resolution == 'NO':
            outcome = 'NO'
        elif resolution in ['MKT', 'CANCEL']:
            outcome = 'CANCELED'

        # Build Polymarket-like dict
        polymarket_format = {
            'id': manifold_market.get('id'),
            'question': question,
            'description': manifold_market.get('description', ''),
            'market_slug': manifold_market.get('slug', ''),
            'end_date': datetime.fromtimestamp(close_time / 1000).isoformat() if close_time else None,
            'resolved': resolution is not None,
            'outcome': outcome,
            'volume': volume,
            'probability': prob,
            'source': 'manifold',
            'category': manifold_market.get('category', 'general'),
            'created_time': manifold_market.get('createdTime'),
            'resolve_time': resolve_time,
            'url': manifold_market.get('url', '')
        }

        return polymarket_format

    def batch_get_resolved_markets(self, total: int = 1000) -> List[Dict]:
        """
        Get large batch of resolved markets with pagination.

        Args:
            total: Total markets to fetch

        Returns:
            List of resolved markets in Polymarket format
        """
        print(f"\nFetching {total} resolved markets from Manifold...")

        all_markets = []
        before_id = None
        batch_size = 1000  # Max per request

        while len(all_markets) < total:
            remaining = total - len(all_markets)
            limit = min(batch_size, remaining)

            markets = self.get_resolved_markets(limit=limit, before=before_id)

            if not markets:
                print(f"   No more markets available (got {len(all_markets)} total)")
                break

            # Convert to Polymarket format
            for m in markets:
                converted = self.convert_to_polymarket_format(m)
                if converted['outcome'] in ['YES', 'NO']:  # Only binary outcomes
                    all_markets.append(converted)

            # Pagination
            if len(markets) == batch_size:
                before_id = markets[-1].get('id')
            else:
                break  # No more pages

            print(f"   Progress: {len(all_markets)}/{total} markets")
            time.sleep(0.5)  # Rate limiting politeness

        print(f"\nOK Total resolved markets fetched: {len(all_markets)}")
        return all_markets

    def get_cross_platform_intelligence(self, polymarket_question: str) -> Dict:
        """
        Get cross-platform intelligence for a Polymarket question.

        Args:
            polymarket_question: Polymarket market question

        Returns:
            Dict with Manifold perspective
        """
        print(f"   Searching Manifold for similar markets...")

        # Search similar markets
        markets = self.search_markets(polymarket_question, limit=10)

        if not markets:
            return {
                'success': False,
                'similar_markets': 0,
                'intelligence': ''
            }

        # Analyze similar markets
        similar_resolved = [m for m in markets if m.get('resolution')]
        yes_count = sum(1 for m in similar_resolved if m.get('resolution') == 'YES')
        no_count = sum(1 for m in similar_resolved if m.get('resolution') == 'NO')

        avg_prob = sum(m.get('probability', 0.5) for m in markets) / len(markets) if markets else 0.5

        intelligence = f"""
CROSS-PLATFORM INTELLIGENCE (Manifold Markets):
- Similar markets found: {len(markets)}
- Resolved markets: {len(similar_resolved)} (YES: {yes_count}, NO: {no_count})
- Average probability: {avg_prob:.1%}
- Historical resolution rate: {yes_count / len(similar_resolved) * 100 if similar_resolved else 50:.1f}% YES
"""

        return {
            'success': True,
            'similar_markets': len(markets),
            'resolved_markets': len(similar_resolved),
            'yes_count': yes_count,
            'no_count': no_count,
            'avg_probability': avg_prob,
            'intelligence': intelligence.strip()
        }


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing Manifold Markets API...\n")

    api = ManifoldMarketsAPI()

    # Test 1: Search markets
    print("TEST 1: Search markets")
    markets = api.search_markets("Bitcoin", limit=5)
    print(f"Found {len(markets)} markets\n")

    # Test 2: Get resolved markets
    print("TEST 2: Get resolved markets")
    resolved = api.get_resolved_markets(limit=10)
    print(f"Found {len(resolved)} resolved markets")
    if resolved:
        print(f"Example: {resolved[0].get('question', 'N/A')[:60]}\n")

    # Test 3: Cross-platform intelligence
    print("TEST 3: Cross-platform intelligence")
    intel = api.get_cross_platform_intelligence("Will Bitcoin reach $100,000 by end of 2026?")
    if intel['success']:
        print(intel['intelligence'])
    else:
        print("No similar markets found")

    print("\nOK Manifold Markets API tests complete!")
