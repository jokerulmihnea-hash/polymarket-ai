"""
Real-time WebSocket Feeds for Polymarket

Provides real-time market updates via WebSocket:
- Live price updates
- Order book changes
- Trade executions
- Market events

Much faster than polling APIs.

Usage:
    from websocket_feeds import PolymarketWebSocket
    ws = PolymarketWebSocket()
    ws.subscribe_to_market(condition_id, callback=on_update)
    ws.start()
"""

import websockets
import asyncio
import json
from typing import Dict, Callable, Optional, List
from datetime import datetime
import threading


class PolymarketWebSocket:
    """
    Real-time WebSocket client for Polymarket.
    """

    def __init__(self, ws_url: str = "wss://ws-subscriptions-clob.polymarket.com/ws/market"):
        """
        Initialize WebSocket client.

        Args:
            ws_url: WebSocket endpoint URL
        """
        self.ws_url = ws_url
        self.websocket = None
        self.subscriptions = {}  # {market_id: callback}
        self.running = False
        self.loop = None
        self.thread = None

        print(f"WebSocket client initialized: {ws_url}")

    def subscribe_to_market(self, condition_id: str, callback: Callable):
        """
        Subscribe to real-time updates for a market.

        Args:
            condition_id: Market condition ID
            callback: Function to call on updates (receives dict)
        """
        self.subscriptions[condition_id] = callback
        print(f"Subscribed to market: {condition_id}")

    def unsubscribe_from_market(self, condition_id: str):
        """
        Unsubscribe from market updates.

        Args:
            condition_id: Market condition ID
        """
        if condition_id in self.subscriptions:
            del self.subscriptions[condition_id]
            print(f"Unsubscribed from market: {condition_id}")

    async def _connect_and_listen(self):
        """
        Connect to WebSocket and listen for messages.
        """
        try:
            async with websockets.connect(self.ws_url) as websocket:
                self.websocket = websocket
                print(f"Connected to WebSocket: {self.ws_url}")

                # Subscribe to all markets
                for condition_id in self.subscriptions.keys():
                    subscribe_msg = {
                        "type": "subscribe",
                        "market": condition_id
                    }
                    await websocket.send(json.dumps(subscribe_msg))
                    print(f"Sent subscription for: {condition_id}")

                # Listen for messages
                while self.running:
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                        self._handle_message(message)

                    except asyncio.TimeoutError:
                        continue
                    except websockets.exceptions.ConnectionClosed:
                        print("WebSocket connection closed")
                        break

        except Exception as e:
            print(f"WebSocket error: {e}")

        finally:
            self.websocket = None
            print("WebSocket disconnected")

    def _handle_message(self, message: str):
        """
        Handle incoming WebSocket message.

        Args:
            message: Raw JSON message
        """
        try:
            data = json.loads(message)

            # Extract market ID
            market_id = data.get('market') or data.get('condition_id')

            if market_id and market_id in self.subscriptions:
                # Parse update
                update = {
                    'market_id': market_id,
                    'timestamp': datetime.now().isoformat(),
                    'type': data.get('type', 'update'),
                    'data': data
                }

                # Extract price if available
                if 'price' in data:
                    update['price'] = float(data['price'])

                # Extract trade data if available
                if 'side' in data and 'size' in data:
                    update['trade'] = {
                        'side': data['side'],
                        'price': float(data.get('price', 0)),
                        'size': float(data.get('size', 0))
                    }

                # Extract order book update if available
                if 'bids' in data or 'asks' in data:
                    update['order_book'] = {
                        'bids': data.get('bids', []),
                        'asks': data.get('asks', [])
                    }

                # Call callback
                callback = self.subscriptions[market_id]
                callback(update)

        except json.JSONDecodeError as e:
            print(f"Error parsing message: {e}")
        except Exception as e:
            print(f"Error handling message: {e}")

    def start(self, blocking: bool = False):
        """
        Start WebSocket connection.

        Args:
            blocking: If True, blocks current thread. If False, runs in background.
        """
        if self.running:
            print("WebSocket already running")
            return

        self.running = True

        if blocking:
            # Run in current thread (blocking)
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            self.loop.run_until_complete(self._connect_and_listen())

        else:
            # Run in background thread
            def run_websocket():
                self.loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self.loop)
                self.loop.run_until_complete(self._connect_and_listen())

            self.thread = threading.Thread(target=run_websocket, daemon=True)
            self.thread.start()
            print("WebSocket started in background thread")

    def stop(self):
        """
        Stop WebSocket connection.
        """
        if not self.running:
            print("WebSocket not running")
            return

        self.running = False

        if self.websocket:
            asyncio.run_coroutine_threadsafe(self.websocket.close(), self.loop)

        if self.thread:
            self.thread.join(timeout=5)

        print("WebSocket stopped")


# ============================================
# INTEGRATION WITH TRADING SYSTEM
# ============================================

class RealTimePriceTracker:
    """
    Track real-time prices for multiple markets.
    """

    def __init__(self):
        self.ws = PolymarketWebSocket()
        self.prices = {}  # {market_id: latest_price}
        self.price_history = {}  # {market_id: [prices]}
        self.trade_counts = {}  # {market_id: trade_count}

    def track_market(self, condition_id: str):
        """
        Start tracking a market's price.

        Args:
            condition_id: Market condition ID
        """
        self.prices[condition_id] = None
        self.price_history[condition_id] = []
        self.trade_counts[condition_id] = 0

        # Subscribe with callback
        self.ws.subscribe_to_market(condition_id, self._on_market_update)

    def _on_market_update(self, update: Dict):
        """
        Handle market update from WebSocket.

        Args:
            update: Update dict from WebSocket
        """
        market_id = update['market_id']

        # Update price
        if 'price' in update:
            self.prices[market_id] = update['price']
            self.price_history[market_id].append({
                'price': update['price'],
                'timestamp': update['timestamp']
            })

            # Keep last 100 prices only
            if len(self.price_history[market_id]) > 100:
                self.price_history[market_id] = self.price_history[market_id][-100:]

        # Count trades
        if 'trade' in update:
            self.trade_counts[market_id] += 1

        # Print update
        print(f"[{update['timestamp']}] Market {market_id[:8]}... - Price: {self.prices[market_id]:.4f}, Trades: {self.trade_counts[market_id]}")

    def get_current_price(self, condition_id: str) -> Optional[float]:
        """
        Get current price for market.

        Args:
            condition_id: Market condition ID

        Returns:
            Latest price or None
        """
        return self.prices.get(condition_id)

    def get_price_change(self, condition_id: str, minutes: int = 5) -> Optional[float]:
        """
        Get price change over last N minutes.

        Args:
            condition_id: Market condition ID
            minutes: Time window

        Returns:
            Price change % or None
        """
        history = self.price_history.get(condition_id, [])

        if len(history) < 2:
            return None

        # Get price from N minutes ago
        now = datetime.now()
        cutoff = now.timestamp() - (minutes * 60)

        old_prices = [h for h in history if datetime.fromisoformat(h['timestamp']).timestamp() < cutoff]

        if old_prices:
            old_price = old_prices[-1]['price']
            current_price = history[-1]['price']
            change_pct = ((current_price - old_price) / old_price) * 100
            return change_pct

        return None

    def start(self):
        """Start WebSocket tracking."""
        self.ws.start(blocking=False)

    def stop(self):
        """Stop WebSocket tracking."""
        self.ws.stop()


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing Real-time WebSocket Feeds...\n")

    # Create tracker
    tracker = RealTimePriceTracker()

    # Test market (you need a valid condition_id)
    # This is a placeholder - replace with actual market ID
    test_market = "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"

    print(f"Tracking market: {test_market[:16]}...\n")

    # Start tracking
    tracker.track_market(test_market)
    tracker.start()

    try:
        # Run for 30 seconds
        print("Listening for updates (30 seconds)...\n")
        import time
        time.sleep(30)

        # Print stats
        print("\n" + "="*70)
        print("TRACKING STATS")
        print("="*70)

        current_price = tracker.get_current_price(test_market)
        if current_price:
            print(f"Current Price: {current_price:.4f}")

        price_change = tracker.get_price_change(test_market, minutes=5)
        if price_change:
            print(f"5-min Price Change: {price_change:+.2f}%")

        trade_count = tracker.trade_counts.get(test_market, 0)
        print(f"Trades Observed: {trade_count}")

    except KeyboardInterrupt:
        print("\n\nStopping...")

    finally:
        tracker.stop()

    print("\nWebSocket feed tests complete!")
