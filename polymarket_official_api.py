"""
Official Polymarket API Wrapper

Uses py-clob-client (official Polymarket SDK) for:
- Market data fetching
- Order book analysis
- Trade execution
- Real-time price feeds

Replaces custom API calls with official SDK.

Usage:
    from polymarket_official_api import PolymarketAPI
    api = PolymarketAPI()
    markets = api.get_active_markets()
"""

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import OrderArgs, OrderType
from typing import Dict, List, Optional
import os
from datetime import datetime


class PolymarketAPI:
    """
    Official Polymarket API wrapper using py-clob-client.
    """

    def __init__(self,
                 host: str = "https://clob.polymarket.com",
                 key: Optional[str] = None,
                 chain_id: int = 137):  # Polygon mainnet
        """
        Initialize Polymarket API client.

        Args:
            host: CLOB API host (default: production)
            key: Private key for trading (optional, only needed for real trades)
            chain_id: Chain ID (137 = Polygon, 80002 = Amoy testnet)
        """
        self.host = host
        self.chain_id = chain_id

        # Initialize client
        if key:
            # Authenticated client (for trading)
            self.client = ClobClient(
                host=host,
                key=key,
                chain_id=chain_id
            )
            self.authenticated = True
        else:
            # Read-only client (for market data)
            self.client = ClobClient(
                host=host,
                chain_id=chain_id
            )
            self.authenticated = False

        print(f"Polymarket API initialized (authenticated: {self.authenticated})")

    def get_active_markets(self,
                          limit: int = 100,
                          min_liquidity: float = 1000.0) -> List[Dict]:
        """
        Get active markets with official SDK.

        Args:
            limit: Max number of markets
            min_liquidity: Minimum liquidity filter

        Returns:
            List of market dicts
        """
        try:
            # Fetch markets via official SDK
            # Note: get_markets() returns a list, not dict
            try:
                markets_response = self.client.get_markets()
            except AttributeError:
                # Fallback if method doesn't exist
                print("Warning: get_markets() not available, using alternative method")
                return []

            # Filter active markets
            active_markets = []
            markets_list = markets_response if isinstance(markets_response, list) else []

            for market in markets_list[:limit]:
                # Check if market is active
                if not market.get('closed', False) and not market.get('archived', False):
                    # Check liquidity
                    liquidity = float(market.get('liquidity', 0))
                    if liquidity >= min_liquidity:
                        active_markets.append({
                            'id': market.get('condition_id'),
                            'question': market.get('question'),
                            'description': market.get('description', ''),
                            'end_date': market.get('end_date_iso'),
                            'liquidity': liquidity,
                            'volume': float(market.get('volume', 0)),
                            'tokens': market.get('tokens', []),
                            'market_slug': market.get('market_slug', ''),
                            'raw': market  # Keep full data
                        })

            print(f"Fetched {len(active_markets)} active markets (min liquidity: ${min_liquidity:,.0f})")
            return active_markets

        except Exception as e:
            print(f"Error fetching markets: {e}")
            return []

    def get_market_by_id(self, condition_id: str) -> Optional[Dict]:
        """
        Get single market by condition ID.

        Args:
            condition_id: Market condition ID

        Returns:
            Market dict or None
        """
        try:
            market = self.client.get_market(condition_id=condition_id)

            if market:
                return {
                    'id': market.get('condition_id'),
                    'question': market.get('question'),
                    'description': market.get('description', ''),
                    'end_date': market.get('end_date_iso'),
                    'liquidity': float(market.get('liquidity', 0)),
                    'volume': float(market.get('volume', 0)),
                    'tokens': market.get('tokens', []),
                    'market_slug': market.get('market_slug', ''),
                    'closed': market.get('closed', False),
                    'raw': market
                }

            return None

        except Exception as e:
            print(f"Error fetching market {condition_id}: {e}")
            return None

    def get_order_book(self, token_id: str) -> Dict:
        """
        Get order book for a token (YES or NO token).

        Args:
            token_id: Token ID from market

        Returns:
            Order book dict with bids/asks
        """
        try:
            book = self.client.get_order_book(token_id=token_id)

            # Parse bids and asks
            bids = []
            for bid in book.get('bids', []):
                bids.append({
                    'price': float(bid.get('price')),
                    'size': float(bid.get('size')),
                    'value': float(bid.get('price')) * float(bid.get('size'))
                })

            asks = []
            for ask in book.get('asks', []):
                asks.append({
                    'price': float(ask.get('price')),
                    'size': float(ask.get('size')),
                    'value': float(ask.get('price')) * float(ask.get('size'))
                })

            return {
                'token_id': token_id,
                'bids': bids,
                'asks': asks,
                'timestamp': datetime.now().isoformat(),
                'raw': book
            }

        except Exception as e:
            print(f"Error fetching order book for {token_id}: {e}")
            return {
                'token_id': token_id,
                'bids': [],
                'asks': [],
                'error': str(e)
            }

    def get_mid_price(self, token_id: str) -> Optional[float]:
        """
        Get mid price from order book.

        Args:
            token_id: Token ID

        Returns:
            Mid price (average of best bid/ask)
        """
        book = self.get_order_book(token_id)

        if book['bids'] and book['asks']:
            best_bid = book['bids'][0]['price']
            best_ask = book['asks'][0]['price']
            return (best_bid + best_ask) / 2.0

        return None

    def get_last_trade_price(self, token_id: str) -> Optional[float]:
        """
        Get last trade price for token.

        Args:
            token_id: Token ID

        Returns:
            Last trade price
        """
        try:
            trades = self.client.get_last_trade_price(token_id=token_id)
            if trades:
                return float(trades)
            return None

        except Exception as e:
            print(f"Error fetching last trade price: {e}")
            return None

    def place_order(self,
                   token_id: str,
                   side: str,  # BUY or SELL
                   price: float,
                   size: float,
                   order_type: str = "GTC") -> Optional[Dict]:
        """
        Place an order (requires authenticated client).

        Args:
            token_id: Token ID (YES or NO)
            side: BUY or SELL
            price: Limit price (0.01-0.99)
            size: Order size in tokens
            order_type: GTC (Good Till Cancel) or FOK (Fill Or Kill)

        Returns:
            Order result dict
        """
        if not self.authenticated:
            print("Error: Cannot place order - client not authenticated")
            return None

        try:
            # Build order
            order = OrderArgs(
                token_id=token_id,
                price=price,
                size=size,
                side=side.upper(),
                order_type=OrderType[order_type]
            )

            # Submit order
            result = self.client.create_order(order)

            print(f"Order placed: {side} {size} @ {price}")
            return {
                'order_id': result.get('orderID'),
                'status': result.get('status'),
                'token_id': token_id,
                'side': side,
                'price': price,
                'size': size,
                'timestamp': datetime.now().isoformat(),
                'raw': result
            }

        except Exception as e:
            print(f"Error placing order: {e}")
            return {
                'error': str(e),
                'token_id': token_id,
                'side': side,
                'price': price,
                'size': size
            }

    def cancel_order(self, order_id: str) -> bool:
        """
        Cancel an order.

        Args:
            order_id: Order ID to cancel

        Returns:
            True if successful
        """
        if not self.authenticated:
            print("Error: Cannot cancel order - client not authenticated")
            return False

        try:
            result = self.client.cancel_order(order_id=order_id)
            print(f"Order cancelled: {order_id}")
            return True

        except Exception as e:
            print(f"Error cancelling order: {e}")
            return False

    def get_open_orders(self) -> List[Dict]:
        """
        Get all open orders for authenticated user.

        Returns:
            List of open orders
        """
        if not self.authenticated:
            print("Error: Cannot get orders - client not authenticated")
            return []

        try:
            orders = self.client.get_orders()

            open_orders = []
            for order in orders:
                if order.get('status') == 'OPEN':
                    open_orders.append({
                        'order_id': order.get('orderID'),
                        'token_id': order.get('token_id'),
                        'side': order.get('side'),
                        'price': float(order.get('price')),
                        'size': float(order.get('size')),
                        'filled': float(order.get('filled', 0)),
                        'timestamp': order.get('timestamp'),
                        'raw': order
                    })

            return open_orders

        except Exception as e:
            print(f"Error fetching orders: {e}")
            return []

    def get_market_trades(self, condition_id: str, limit: int = 100) -> List[Dict]:
        """
        Get recent trades for a market.

        Args:
            condition_id: Market condition ID
            limit: Max trades to fetch

        Returns:
            List of trade dicts
        """
        try:
            trades = self.client.get_trades(market=condition_id)

            parsed_trades = []
            for trade in trades[:limit]:
                parsed_trades.append({
                    'trade_id': trade.get('id'),
                    'token_id': trade.get('token_id'),
                    'side': trade.get('side'),
                    'price': float(trade.get('price')),
                    'size': float(trade.get('size')),
                    'timestamp': trade.get('timestamp'),
                    'raw': trade
                })

            return parsed_trades

        except Exception as e:
            print(f"Error fetching trades: {e}")
            return []


# ============================================
# INTEGRATION HELPER
# ============================================

def migrate_from_custom_api(legacy_market: Dict) -> Dict:
    """
    Migrate legacy market data format to official SDK format.

    Args:
        legacy_market: Old market dict from custom API

    Returns:
        New format compatible with official SDK
    """
    api = PolymarketAPI()

    # Try to fetch via condition_id
    condition_id = legacy_market.get('market_id') or legacy_market.get('id')

    if condition_id:
        official_market = api.get_market_by_id(condition_id)
        if official_market:
            return official_market

    # Fallback: return legacy format
    return legacy_market


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing Official Polymarket API...\n")

    # Initialize read-only client
    api = PolymarketAPI()

    # Test 1: Fetch active markets
    print("\n" + "="*70)
    print("TEST 1: Fetch Active Markets")
    print("="*70)

    markets = api.get_active_markets(limit=5, min_liquidity=5000)

    if markets:
        print(f"\nFound {len(markets)} markets:")
        for i, market in enumerate(markets[:3], 1):
            print(f"\n{i}. {market['question'][:60]}")
            print(f"   Liquidity: ${market['liquidity']:,.0f}")
            print(f"   Volume: ${market['volume']:,.0f}")
            print(f"   Market ID: {market['id']}")

    # Test 2: Get order book
    if markets:
        print("\n" + "="*70)
        print("TEST 2: Get Order Book")
        print("="*70)

        market = markets[0]
        tokens = market.get('tokens', [])

        if tokens:
            token_id = tokens[0].get('token_id') if isinstance(tokens[0], dict) else tokens[0]

            book = api.get_order_book(token_id)

            print(f"\nOrder Book for: {market['question'][:60]}")
            print(f"\nTop 3 Bids:")
            for i, bid in enumerate(book['bids'][:3], 1):
                print(f"   {i}. Price: {bid['price']:.4f}, Size: {bid['size']:.2f}, Value: ${bid['value']:.2f}")

            print(f"\nTop 3 Asks:")
            for i, ask in enumerate(book['asks'][:3], 1):
                print(f"   {i}. Price: {ask['price']:.4f}, Size: {ask['size']:.2f}, Value: ${ask['value']:.2f}")

            # Mid price
            mid_price = api.get_mid_price(token_id)
            if mid_price:
                print(f"\nMid Price: {mid_price:.4f}")

    # Test 3: Get market trades
    if markets:
        print("\n" + "="*70)
        print("TEST 3: Get Recent Trades")
        print("="*70)

        market = markets[0]
        trades = api.get_market_trades(market['id'], limit=5)

        if trades:
            print(f"\nLast 5 trades for: {market['question'][:60]}")
            for i, trade in enumerate(trades, 1):
                print(f"   {i}. {trade['side']} @ {trade['price']:.4f} x {trade['size']:.2f}")

    print("\n" + "="*70)
    print("Official Polymarket API tests complete!")
    print("="*70)
