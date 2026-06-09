"""
Order Book Analysis Tools

Advanced order book analytics for Polymarket:
- Depth analysis (support/resistance)
- Liquidity metrics
- Whale detection from order size
- Spread analysis
- Market pressure indicators
- Order book imbalance

Much more sophisticated than volume-based analysis.

Usage:
    from orderbook_analysis import OrderBookAnalyzer
    from polymarket_official_api import PolymarketAPI

    api = PolymarketAPI()
    analyzer = OrderBookAnalyzer()

    book = api.get_order_book(token_id)
    analysis = analyzer.analyze_order_book(book)
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime
import statistics


class OrderBookAnalyzer:
    """
    Analyze order books for trading signals.
    """

    def __init__(self,
                 whale_threshold: float = 10000.0,  # $10k+ orders = whale
                 depth_levels: int = 10):  # Analyze top 10 price levels
        """
        Initialize analyzer.

        Args:
            whale_threshold: Minimum order size ($) to classify as whale
            depth_levels: Number of price levels to analyze
        """
        self.whale_threshold = whale_threshold
        self.depth_levels = depth_levels

    def analyze_order_book(self, order_book: Dict) -> Dict:
        """
        Complete order book analysis.

        Args:
            order_book: Order book from PolymarketAPI.get_order_book()

        Returns:
            Analysis dict with metrics
        """
        bids = order_book.get('bids', [])
        asks = order_book.get('asks', [])

        if not bids or not asks:
            return {
                'valid': False,
                'error': 'Empty order book'
            }

        # 1. Spread Analysis
        spread = self._calculate_spread(bids, asks)

        # 2. Depth Analysis
        depth = self._calculate_depth(bids, asks)

        # 3. Liquidity Metrics
        liquidity = self._calculate_liquidity(bids, asks)

        # 4. Whale Detection
        whales = self._detect_whales(bids, asks)

        # 5. Order Book Imbalance
        imbalance = self._calculate_imbalance(bids, asks)

        # 6. Market Pressure
        pressure = self._calculate_market_pressure(bids, asks, imbalance)

        # 7. Support/Resistance Levels
        levels = self._identify_support_resistance(bids, asks)

        # 8. Trading Signal
        signal = self._generate_trading_signal(spread, imbalance, pressure, whales)

        return {
            'valid': True,
            'timestamp': datetime.now().isoformat(),
            'token_id': order_book.get('token_id'),
            'spread': spread,
            'depth': depth,
            'liquidity': liquidity,
            'whales': whales,
            'imbalance': imbalance,
            'market_pressure': pressure,
            'support_resistance': levels,
            'trading_signal': signal
        }

    def _calculate_spread(self, bids: List[Dict], asks: List[Dict]) -> Dict:
        """
        Calculate bid-ask spread.

        Args:
            bids: List of bids
            asks: List of asks

        Returns:
            Spread metrics
        """
        if not bids or not asks:
            return {'bid_ask_spread': None, 'spread_pct': None}

        best_bid = bids[0]['price']
        best_ask = asks[0]['price']

        spread = best_ask - best_bid
        mid_price = (best_bid + best_ask) / 2.0
        spread_pct = (spread / mid_price) * 100 if mid_price > 0 else 0

        return {
            'best_bid': best_bid,
            'best_ask': best_ask,
            'bid_ask_spread': spread,
            'spread_pct': spread_pct,
            'mid_price': mid_price,
            'tight_spread': spread_pct < 1.0  # < 1% = tight
        }

    def _calculate_depth(self, bids: List[Dict], asks: List[Dict]) -> Dict:
        """
        Calculate order book depth.

        Args:
            bids: List of bids
            asks: List of asks

        Returns:
            Depth metrics
        """
        # Sum top N levels
        bid_depth = sum(b['value'] for b in bids[:self.depth_levels])
        ask_depth = sum(a['value'] for a in asks[:self.depth_levels])

        total_depth = bid_depth + ask_depth

        return {
            'bid_depth': bid_depth,
            'ask_depth': ask_depth,
            'total_depth': total_depth,
            'depth_ratio': bid_depth / ask_depth if ask_depth > 0 else 0,
            'deep_book': total_depth > 5000  # > $5k = deep
        }

    def _calculate_liquidity(self, bids: List[Dict], asks: List[Dict]) -> Dict:
        """
        Calculate liquidity metrics.

        Args:
            bids: List of bids
            asks: List of asks

        Returns:
            Liquidity metrics
        """
        # Total liquidity (all orders)
        total_bid_liquidity = sum(b['value'] for b in bids)
        total_ask_liquidity = sum(a['value'] for a in asks)
        total_liquidity = total_bid_liquidity + total_ask_liquidity

        # Average order size
        avg_bid_size = statistics.mean([b['size'] for b in bids]) if bids else 0
        avg_ask_size = statistics.mean([a['size'] for a in asks]) if asks else 0

        # Number of orders
        num_bids = len(bids)
        num_asks = len(asks)

        return {
            'total_liquidity': total_liquidity,
            'bid_liquidity': total_bid_liquidity,
            'ask_liquidity': total_ask_liquidity,
            'avg_bid_size': avg_bid_size,
            'avg_ask_size': avg_ask_size,
            'num_bids': num_bids,
            'num_asks': num_asks,
            'liquidity_score': min(total_liquidity / 10000, 10)  # 0-10 scale
        }

    def _detect_whales(self, bids: List[Dict], asks: List[Dict]) -> Dict:
        """
        Detect whale orders (large size).

        Args:
            bids: List of bids
            asks: List of asks

        Returns:
            Whale detection results
        """
        # Find whale orders
        whale_bids = [b for b in bids if b['value'] >= self.whale_threshold]
        whale_asks = [a for a in asks if a['value'] >= self.whale_threshold]

        # Total whale size
        whale_bid_size = sum(b['value'] for b in whale_bids)
        whale_ask_size = sum(a['value'] for a in whale_asks)

        # Whale side (who has more firepower?)
        if whale_bid_size > whale_ask_size * 1.5:
            whale_side = 'BUY'
            whale_strength = 'STRONG'
        elif whale_ask_size > whale_bid_size * 1.5:
            whale_side = 'SELL'
            whale_strength = 'STRONG'
        elif whale_bid_size > whale_ask_size:
            whale_side = 'BUY'
            whale_strength = 'WEAK'
        elif whale_ask_size > whale_bid_size:
            whale_side = 'SELL'
            whale_strength = 'WEAK'
        else:
            whale_side = 'NEUTRAL'
            whale_strength = 'BALANCED'

        return {
            'whale_bids': len(whale_bids),
            'whale_asks': len(whale_asks),
            'whale_bid_size': whale_bid_size,
            'whale_ask_size': whale_ask_size,
            'whale_side': whale_side,
            'whale_strength': whale_strength,
            'whales_detected': len(whale_bids) + len(whale_asks) > 0
        }

    def _calculate_imbalance(self, bids: List[Dict], asks: List[Dict]) -> Dict:
        """
        Calculate order book imbalance.

        Args:
            bids: List of bids
            asks: List of asks

        Returns:
            Imbalance metrics
        """
        # Top N levels
        bid_volume = sum(b['size'] for b in bids[:self.depth_levels])
        ask_volume = sum(a['size'] for a in asks[:self.depth_levels])

        total_volume = bid_volume + ask_volume

        if total_volume == 0:
            return {
                'imbalance_ratio': 0,
                'imbalance_pct': 0,
                'dominant_side': 'NEUTRAL'
            }

        # Imbalance ratio: +1 = all bids, -1 = all asks, 0 = balanced
        imbalance_ratio = (bid_volume - ask_volume) / total_volume

        # Percentage imbalance
        imbalance_pct = abs(imbalance_ratio) * 100

        # Dominant side
        if imbalance_ratio > 0.2:
            dominant_side = 'BUY'
        elif imbalance_ratio < -0.2:
            dominant_side = 'SELL'
        else:
            dominant_side = 'NEUTRAL'

        return {
            'bid_volume': bid_volume,
            'ask_volume': ask_volume,
            'imbalance_ratio': imbalance_ratio,
            'imbalance_pct': imbalance_pct,
            'dominant_side': dominant_side,
            'heavily_imbalanced': imbalance_pct > 50
        }

    def _calculate_market_pressure(self, bids: List[Dict], asks: List[Dict], imbalance: Dict) -> Dict:
        """
        Calculate market buy/sell pressure.

        Args:
            bids: List of bids
            asks: List of asks
            imbalance: Imbalance dict

        Returns:
            Market pressure metrics
        """
        # Pressure = imbalance + whale influence
        base_pressure = imbalance['imbalance_ratio']

        # Whale detection
        whale_bids = sum(1 for b in bids if b['value'] >= self.whale_threshold)
        whale_asks = sum(1 for a in asks if a['value'] >= self.whale_threshold)

        # Whale pressure adjustment (+/- 0.2 per whale)
        whale_pressure = (whale_bids - whale_asks) * 0.1

        # Total pressure
        total_pressure = base_pressure + whale_pressure

        # Clamp to [-1, 1]
        total_pressure = max(-1.0, min(1.0, total_pressure))

        # Categorize pressure
        if total_pressure > 0.5:
            pressure_label = 'STRONG_BUY'
        elif total_pressure > 0.2:
            pressure_label = 'BUY'
        elif total_pressure < -0.5:
            pressure_label = 'STRONG_SELL'
        elif total_pressure < -0.2:
            pressure_label = 'SELL'
        else:
            pressure_label = 'NEUTRAL'

        return {
            'base_pressure': base_pressure,
            'whale_pressure': whale_pressure,
            'total_pressure': total_pressure,
            'pressure_label': pressure_label,
            'high_pressure': abs(total_pressure) > 0.5
        }

    def _identify_support_resistance(self, bids: List[Dict], asks: List[Dict]) -> Dict:
        """
        Identify support and resistance price levels.

        Args:
            bids: List of bids
            asks: List of asks

        Returns:
            Support/resistance levels
        """
        # Support = strong bid clusters
        # Resistance = strong ask clusters

        # Find largest bid (support)
        if bids:
            largest_bid = max(bids[:self.depth_levels], key=lambda b: b['value'])
            support_price = largest_bid['price']
            support_strength = largest_bid['value']
        else:
            support_price = None
            support_strength = 0

        # Find largest ask (resistance)
        if asks:
            largest_ask = max(asks[:self.depth_levels], key=lambda a: a['value'])
            resistance_price = largest_ask['price']
            resistance_strength = largest_ask['value']
        else:
            resistance_price = None
            resistance_strength = 0

        return {
            'support_price': support_price,
            'support_strength': support_strength,
            'resistance_price': resistance_price,
            'resistance_strength': resistance_strength,
            'strong_support': support_strength > 5000,
            'strong_resistance': resistance_strength > 5000
        }

    def _generate_trading_signal(self, spread: Dict, imbalance: Dict, pressure: Dict, whales: Dict) -> Dict:
        """
        Generate trading signal from order book analysis.

        Args:
            spread: Spread metrics
            imbalance: Imbalance metrics
            pressure: Market pressure metrics
            whales: Whale detection results

        Returns:
            Trading signal
        """
        # Signal strength: 0-100
        signal_strength = 0
        signal_direction = 'HOLD'
        reasons = []

        # 1. Pressure signal (40% weight)
        if pressure['pressure_label'] == 'STRONG_BUY':
            signal_strength += 40
            signal_direction = 'BUY'
            reasons.append("Strong buy pressure detected")
        elif pressure['pressure_label'] == 'BUY':
            signal_strength += 20
            signal_direction = 'BUY'
            reasons.append("Moderate buy pressure")
        elif pressure['pressure_label'] == 'STRONG_SELL':
            signal_strength += 40
            signal_direction = 'SELL'
            reasons.append("Strong sell pressure detected")
        elif pressure['pressure_label'] == 'SELL':
            signal_strength += 20
            signal_direction = 'SELL'
            reasons.append("Moderate sell pressure")

        # 2. Whale signal (30% weight)
        if whales['whales_detected']:
            if whales['whale_side'] == 'BUY' and whales['whale_strength'] == 'STRONG':
                signal_strength += 30
                if signal_direction != 'SELL':
                    signal_direction = 'BUY'
                reasons.append(f"Whale buy orders detected (${whales['whale_bid_size']:,.0f})")
            elif whales['whale_side'] == 'SELL' and whales['whale_strength'] == 'STRONG':
                signal_strength += 30
                if signal_direction != 'BUY':
                    signal_direction = 'SELL'
                reasons.append(f"Whale sell orders detected (${whales['whale_ask_size']:,.0f})")

        # 3. Imbalance signal (20% weight)
        if imbalance['heavily_imbalanced']:
            signal_strength += 20
            reasons.append(f"Heavy order book imbalance ({imbalance['imbalance_pct']:.0f}%)")

        # 4. Spread penalty (10% weight)
        if not spread['tight_spread']:
            signal_strength -= 10
            reasons.append(f"Wide spread ({spread['spread_pct']:.2f}%)")

        # Clamp signal strength
        signal_strength = max(0, min(100, signal_strength))

        # Final decision
        if signal_strength >= 60:
            confidence = 'HIGH'
        elif signal_strength >= 40:
            confidence = 'MEDIUM'
        else:
            confidence = 'LOW'

        return {
            'signal_direction': signal_direction,
            'signal_strength': signal_strength,
            'confidence': confidence,
            'reasons': reasons,
            'actionable': signal_strength >= 50 and confidence != 'LOW'
        }


# ============================================
# INTEGRATION HELPER
# ============================================

def analyze_market_orderbook(api, condition_id: str, token_id: str) -> Dict:
    """
    Analyze order book for a market using official API.

    Args:
        api: PolymarketAPI instance
        condition_id: Market condition ID
        token_id: Token ID (YES or NO)

    Returns:
        Complete analysis
    """
    # Fetch order book
    order_book = api.get_order_book(token_id)

    # Analyze
    analyzer = OrderBookAnalyzer()
    analysis = analyzer.analyze_order_book(order_book)

    return analysis


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing Order Book Analysis...\n")

    # Mock order book for testing
    mock_book = {
        'token_id': 'test_token',
        'bids': [
            {'price': 0.55, 'size': 1000, 'value': 550},
            {'price': 0.54, 'size': 2000, 'value': 1080},
            {'price': 0.53, 'size': 15000, 'value': 7950},  # Whale
            {'price': 0.52, 'size': 500, 'value': 260},
            {'price': 0.51, 'size': 800, 'value': 408},
        ],
        'asks': [
            {'price': 0.56, 'size': 800, 'value': 448},
            {'price': 0.57, 'size': 1200, 'value': 684},
            {'price': 0.58, 'size': 500, 'value': 290},
            {'price': 0.59, 'size': 1000, 'value': 590},
            {'price': 0.60, 'size': 2000, 'value': 1200},
        ]
    }

    # Analyze
    analyzer = OrderBookAnalyzer()
    analysis = analyzer.analyze_order_book(mock_book)

    # Print results
    print("="*70)
    print("ORDER BOOK ANALYSIS")
    print("="*70)

    print(f"\nSPREAD:")
    print(f"   Bid-Ask Spread: {analysis['spread']['bid_ask_spread']:.4f} ({analysis['spread']['spread_pct']:.2f}%)")
    print(f"   Mid Price: {analysis['spread']['mid_price']:.4f}")
    print(f"   Tight Spread: {analysis['spread']['tight_spread']}")

    print(f"\nDEPTH:")
    print(f"   Bid Depth: ${analysis['depth']['bid_depth']:,.2f}")
    print(f"   Ask Depth: ${analysis['depth']['ask_depth']:,.2f}")
    print(f"   Total Depth: ${analysis['depth']['total_depth']:,.2f}")
    print(f"   Deep Book: {analysis['depth']['deep_book']}")

    print(f"\nLIQUIDITY:")
    print(f"   Total Liquidity: ${analysis['liquidity']['total_liquidity']:,.2f}")
    print(f"   Liquidity Score: {analysis['liquidity']['liquidity_score']:.1f}/10")

    print(f"\nWHALES:")
    print(f"   Whales Detected: {analysis['whales']['whales_detected']}")
    print(f"   Whale Bids: {analysis['whales']['whale_bids']} (${analysis['whales']['whale_bid_size']:,.2f})")
    print(f"   Whale Asks: {analysis['whales']['whale_asks']} (${analysis['whales']['whale_ask_size']:,.2f})")
    print(f"   Whale Side: {analysis['whales']['whale_side']} ({analysis['whales']['whale_strength']})")

    print(f"\nIMBALANCE:")
    print(f"   Imbalance Ratio: {analysis['imbalance']['imbalance_ratio']:.2f}")
    print(f"   Dominant Side: {analysis['imbalance']['dominant_side']}")
    print(f"   Heavily Imbalanced: {analysis['imbalance']['heavily_imbalanced']}")

    print(f"\nMARKET PRESSURE:")
    print(f"   Total Pressure: {analysis['market_pressure']['total_pressure']:.2f}")
    print(f"   Pressure Label: {analysis['market_pressure']['pressure_label']}")

    print(f"\nSUPPORT/RESISTANCE:")
    print(f"   Support: {analysis['support_resistance']['support_price']:.4f} (${analysis['support_resistance']['support_strength']:,.0f})")
    print(f"   Resistance: {analysis['support_resistance']['resistance_price']:.4f} (${analysis['support_resistance']['resistance_strength']:,.0f})")

    print(f"\nTRADING SIGNAL:")
    print(f"   Direction: {analysis['trading_signal']['signal_direction']}")
    print(f"   Strength: {analysis['trading_signal']['signal_strength']}/100")
    print(f"   Confidence: {analysis['trading_signal']['confidence']}")
    print(f"   Actionable: {analysis['trading_signal']['actionable']}")
    print(f"   Reasons:")
    for reason in analysis['trading_signal']['reasons']:
        print(f"      - {reason}")

    print("\n" + "="*70)
    print("Order Book Analysis tests complete!")
    print("="*70)
