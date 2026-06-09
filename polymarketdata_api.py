"""
PolymarketData.co API Integration

Official API: https://app.polymarketdata.co/
Provides historical market data, outcomes, and analytics.

Usage:
    from polymarketdata_api import PolymarketDataAPI

    api = PolymarketDataAPI(api_key="your_key")
    resolved_markets = api.get_resolved_markets(limit=100)
"""

import os
import requests
from typing import Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

class PolymarketDataAPI:
    """
    Client for PolymarketData.co API.

    Provides access to:
    - Historical market data
    - Resolved markets with outcomes
    - Market analytics and statistics
    - Trading volume data
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize API client.

        Args:
            api_key: API key from app.polymarketdata.co (or from .env)
        """
        self.api_key = api_key or os.getenv('POLYMARKETDATA_API_KEY')
        self.base_url = "https://api.polymarketdata.co/v1"  # Adjust based on docs

        if not self.api_key:
            raise ValueError("POLYMARKETDATA_API_KEY required (add to .env)")

        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }

        print(f"PolymarketData.co API initialized")

    def get_resolved_markets(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        Get resolved markets with actual outcomes.

        Args:
            limit: Number of markets to return
            offset: Pagination offset

        Returns:
            List of resolved market dicts with outcomes
        """
        try:
            endpoint = f"{self.base_url}/markets/resolved"
            params = {
                'limit': limit,
                'offset': offset
            }

            response = requests.get(
                endpoint,
                headers=self.headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            markets = data.get('markets', [])

            print(f"Loaded {len(markets)} resolved markets from PolymarketData.co")
            return markets

        except requests.exceptions.RequestException as e:
            print(f"ERROR fetching resolved markets: {e}")
            return []

    def get_market_details(self, market_id: str) -> Optional[Dict]:
        """
        Get detailed information for a specific market.

        Args:
            market_id: Market ID

        Returns:
            Market details dict or None
        """
        try:
            endpoint = f"{self.base_url}/markets/{market_id}"

            response = requests.get(
                endpoint,
                headers=self.headers,
                timeout=30
            )
            response.raise_for_status()

            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"ERROR fetching market {market_id}: {e}")
            return None

    def get_market_history(self, market_id: str, interval: str = '1h') -> List[Dict]:
        """
        Get historical price data for a market.

        Args:
            market_id: Market ID
            interval: Time interval ('1m', '5m', '1h', '1d')

        Returns:
            List of historical price points
        """
        try:
            endpoint = f"{self.base_url}/markets/{market_id}/history"
            params = {'interval': interval}

            response = requests.get(
                endpoint,
                headers=self.headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            return data.get('history', [])

        except requests.exceptions.RequestException as e:
            print(f"ERROR fetching history for {market_id}: {e}")
            return []

    def get_market_trades(self, market_id: str, limit: int = 100) -> List[Dict]:
        """
        Get recent trades for a market.

        Args:
            market_id: Market ID
            limit: Number of trades to return

        Returns:
            List of trade dicts
        """
        try:
            endpoint = f"{self.base_url}/markets/{market_id}/trades"
            params = {'limit': limit}

            response = requests.get(
                endpoint,
                headers=self.headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            return data.get('trades', [])

        except requests.exceptions.RequestException as e:
            print(f"ERROR fetching trades for {market_id}: {e}")
            return []

    def search_markets(self, query: str, resolved: Optional[bool] = None) -> List[Dict]:
        """
        Search markets by query.

        Args:
            query: Search query
            resolved: Filter by resolution status (True/False/None)

        Returns:
            List of matching markets
        """
        try:
            endpoint = f"{self.base_url}/markets/search"
            params = {'q': query}

            if resolved is not None:
                params['resolved'] = str(resolved).lower()

            response = requests.get(
                endpoint,
                headers=self.headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()

            data = response.json()
            return data.get('markets', [])

        except requests.exceptions.RequestException as e:
            print(f"ERROR searching markets: {e}")
            return []


# ============================================
# Backtest Integration
# ============================================

def load_resolved_markets_from_api(api_key: str, limit: int = 1000) -> List[Dict]:
    """
    Load resolved markets from PolymarketData.co API for backtesting.

    Args:
        api_key: API key
        limit: Number of markets to load

    Returns:
        List of markets formatted for backtest
    """
    api = PolymarketDataAPI(api_key=api_key)

    # Load resolved markets
    all_markets = []
    batch_size = 100
    offset = 0

    while len(all_markets) < limit:
        batch = api.get_resolved_markets(limit=batch_size, offset=offset)

        if not batch:
            break  # No more markets

        all_markets.extend(batch)
        offset += batch_size

        if len(batch) < batch_size:
            break  # Last batch

    print(f"Loaded {len(all_markets)} resolved markets for backtesting")

    # Format for backtest
    formatted = []
    for market in all_markets:
        formatted.append({
            'id': market.get('id'),
            'question': market.get('question'),
            'yes_price': float(market.get('yes_price', 0.5)),
            'volume_24h': float(market.get('volume', 0)),
            'specialty': market.get('category', 'general'),
            'outcome': market.get('outcome'),  # YES/NO/DRAW
            'resolved': True,
            'end_date_iso': market.get('end_date')
        })

    return formatted[:limit]


# ============================================
# CLI Test
# ============================================

if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

    print("=" * 70)
    print("POLYMARKETDATA.CO API TEST")
    print("=" * 70)

    try:
        api = PolymarketDataAPI()

        # Test 1: Get resolved markets
        print("\n1. Loading resolved markets...")
        markets = api.get_resolved_markets(limit=10)
        print(f"   Loaded {len(markets)} markets")

        if markets:
            sample = markets[0]
            print(f"\n   Sample market:")
            print(f"   - ID: {sample.get('id')}")
            print(f"   - Question: {sample.get('question')[:60]}")
            print(f"   - Outcome: {sample.get('outcome')}")
            print(f"   - Volume: ${sample.get('volume', 0):,.0f}")

        # Test 2: Search markets
        print("\n2. Searching for Bitcoin markets...")
        btc_markets = api.search_markets("bitcoin", resolved=True)
        print(f"   Found {len(btc_markets)} Bitcoin markets")

        print("\n" + "=" * 70)
        print("API TEST COMPLETE")
        print("=" * 70)
        print("\nReady to use for backtesting!")
        print("Add to .env: POLYMARKETDATA_API_KEY=your_key")

    except ValueError as e:
        print(f"\nERROR: {e}")
        print("Please add POLYMARKETDATA_API_KEY to your .env file")
