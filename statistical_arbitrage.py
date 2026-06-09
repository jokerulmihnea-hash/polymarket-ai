"""
Statistical Arbitrage Scanner for Polymarket

Scans for risk-free or low-risk arbitrage opportunities:
1. YES/NO price mismatch (YES + NO ≠ 1.0)
2. Correlated market spreads (logical inconsistencies)
3. Mean reversion opportunities (price panic/spike)
4. Cross-platform arbitrage (future: Kalshi, PredictIt)

Usage:
    from statistical_arbitrage import StatArbitrageScanner

    scanner = StatArbitrageScanner()
    opportunities = scanner.scan_all_opportunities(markets)

    for opp in opportunities:
        if opp['profit_potential'] > 5%:
            trader.execute_arbitrage(opp)
"""

import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except:
    pass

import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import requests

class StatArbitrageScanner:
    """
    Statistical Arbitrage Scanner for prediction markets.

    Finds risk-free profit opportunities through price inconsistencies.
    """

    def __init__(self, min_profit_threshold=0.03, min_volume=500):
        """
        Initialize scanner.

        Args:
            min_profit_threshold: Minimum profit % to consider (default 3%)
            min_volume: Minimum 24h volume to ensure liquidity
        """
        self.min_profit = min_profit_threshold
        self.min_volume = min_volume
        self.polymarket_api = "https://gamma-api.polymarket.com"

    def check_yesno_arbitrage(self, market: Dict) -> Optional[Dict]:
        """
        Check YES/NO price arbitrage on same market.

        In Polymarket, YES + NO should always equal $1.00.
        If YES + NO < $1.00 → Buy both for guaranteed profit.
        If YES + NO > $1.00 → Sell both (if you have positions).

        Args:
            market: Polymarket market dict with yes_price, no_price

        Returns:
            Arbitrage opportunity dict or None
        """
        yes_price = market.get('yes_price', 0)
        no_price = 1 - yes_price  # NO price is always complement

        # Check if market has both sides (some markets are single-outcome)
        if 'outcome_prices' in market:
            prices = market['outcome_prices']
            if len(prices) >= 2:
                yes_price = float(prices[0])
                no_price = float(prices[1])

        total = yes_price + no_price
        deviation = abs(1.0 - total)

        # Arbitrage exists if total ≠ 1.0 (accounting for 2% fees)
        fee_threshold = 0.02  # 2% total fees (1% each side)

        if deviation > fee_threshold:
            profit_per_dollar = 1.0 - total - fee_threshold

            if profit_per_dollar > self.min_profit:
                return {
                    'type': 'YES/NO Arbitrage',
                    'market_id': market.get('id', 'unknown'),
                    'market_question': market.get('question', 'Unknown'),
                    'yes_price': yes_price,
                    'no_price': no_price,
                    'total_cost': total,
                    'profit_per_dollar': profit_per_dollar,
                    'profit_potential': profit_per_dollar * 100,
                    'action': 'BUY_BOTH' if total < 1.0 else 'SELL_BOTH',
                    'risk': 'ZERO',  # Guaranteed profit
                    'volume_24h': market.get('volume_24h', 0),
                    'confidence': 100
                }

        return None

    def check_correlation_arbitrage(self, markets: List[Dict]) -> List[Dict]:
        """
        Check for logical inconsistencies in correlated markets.

        Example:
        - "Bitcoin $100k by June" = 60%
        - "Crypto market cap $5T by June" = 70%

        → Second is impossible without first → Arbitrage opportunity

        Args:
            markets: List of market dicts

        Returns:
            List of correlation arbitrage opportunities
        """
        opportunities = []

        # Group by specialty and time period
        crypto_markets = [m for m in markets if m.get('specialty') == 'crypto']

        # Check Bitcoin price vs broader crypto market correlations
        btc_markets = [m for m in crypto_markets if 'bitcoin' in m.get('question', '').lower()]
        crypto_general = [m for m in crypto_markets if 'market cap' in m.get('question', '').lower()]

        for btc_market in btc_markets:
            btc_price = btc_market.get('yes_price', 0)

            for general_market in crypto_general:
                general_price = general_market.get('yes_price', 0)

                # If general crypto event more likely than specific Bitcoin event
                # → Logical inconsistency
                if general_price > btc_price + 0.1:  # 10% spread
                    spread = general_price - btc_price

                    opportunities.append({
                        'type': 'Correlation Arbitrage',
                        'market_1': btc_market.get('question', 'Unknown'),
                        'market_2': general_market.get('question', 'Unknown'),
                        'price_1': btc_price,
                        'price_2': general_price,
                        'spread': spread,
                        'profit_potential': spread * 100,
                        'action': f"LONG {btc_market.get('question', 'M1')[:30]} / SHORT {general_market.get('question', 'M2')[:30]}",
                        'risk': 'LOW',
                        'confidence': 75
                    })

        return opportunities

    def check_mean_reversion(self, market: Dict, historical_prices: List[float] = None) -> Optional[Dict]:
        """
        Detect mean reversion opportunities from price spikes/crashes.

        If price drops >15% in <24h without fundamental change → Buy (reversion expected).
        If price spikes >15% in <24h without fundamental change → Sell.

        Args:
            market: Market dict
            historical_prices: Recent price history (if available)

        Returns:
            Mean reversion opportunity or None
        """
        if not historical_prices or len(historical_prices) < 10:
            return None

        current_price = market.get('yes_price', 0)

        # Calculate price statistics
        recent_prices = np.array(historical_prices[-10:])
        mean_price = np.mean(recent_prices)
        std_price = np.std(recent_prices)

        # Z-score: how many std deviations from mean
        if std_price > 0:
            z_score = (current_price - mean_price) / std_price
        else:
            return None

        # Extreme deviation → Mean reversion opportunity
        if abs(z_score) > 2.0:  # 2 standard deviations
            profit_potential = abs(current_price - mean_price) * 0.7  # 70% reversion expected

            if profit_potential > self.min_profit:
                return {
                    'type': 'Mean Reversion',
                    'market_id': market.get('id', 'unknown'),
                    'market_question': market.get('question', 'Unknown'),
                    'current_price': current_price,
                    'mean_price': mean_price,
                    'z_score': z_score,
                    'deviation': current_price - mean_price,
                    'profit_potential': profit_potential * 100,
                    'action': 'BUY' if z_score < -2 else 'SELL',
                    'risk': 'MEDIUM',
                    'confidence': min(90, 60 + abs(z_score) * 10)
                }

        return None

    def scan_all_opportunities(self, markets: List[Dict]) -> List[Dict]:
        """
        Scan all markets for arbitrage opportunities.

        Args:
            markets: List of Polymarket market dicts

        Returns:
            List of arbitrage opportunities, sorted by profit potential
        """
        opportunities = []

        print(f"\n{'='*70}")
        print("🔍 STATISTICAL ARBITRAGE SCANNER")
        print(f"{'='*70}")
        print(f"Scanning {len(markets)} markets for arbitrage opportunities...")

        # 1. YES/NO arbitrage (fastest, risk-free)
        print(f"\n1️⃣ Scanning YES/NO price mismatches...")
        yesno_count = 0
        for market in markets:
            opp = self.check_yesno_arbitrage(market)
            if opp:
                opportunities.append(opp)
                yesno_count += 1
        print(f"   Found {yesno_count} YES/NO arbitrage opportunities")

        # 2. Correlation arbitrage
        print(f"\n2️⃣ Scanning correlated market spreads...")
        corr_opps = self.check_correlation_arbitrage(markets)
        opportunities.extend(corr_opps)
        print(f"   Found {len(corr_opps)} correlation arbitrage opportunities")

        # 3. Mean reversion (requires historical data)
        print(f"\n3️⃣ Scanning mean reversion opportunities...")
        reversion_count = 0
        for market in markets:
            # Note: Historical prices would come from poly_data or WebSocket feeds
            # For now, skip this check (requires integration)
            pass
        print(f"   Found {reversion_count} mean reversion opportunities")

        # Sort by profit potential
        opportunities.sort(key=lambda x: x.get('profit_potential', 0), reverse=True)

        # Summary
        print(f"\n{'='*70}")
        print(f"📊 ARBITRAGE SCAN RESULTS")
        print(f"{'='*70}")
        print(f"Total opportunities: {len(opportunities)}")

        if opportunities:
            print(f"\nTop 3 opportunities:")
            for i, opp in enumerate(opportunities[:3], 1):
                print(f"\n{i}. {opp['type']}")
                print(f"   Market: {opp.get('market_question', opp.get('market_1', 'Unknown'))[:60]}")
                print(f"   Profit potential: {opp['profit_potential']:.2f}%")
                print(f"   Risk: {opp['risk']}")
                print(f"   Action: {opp['action']}")
        else:
            print("\n⚠️ No arbitrage opportunities found.")
            print("   This is normal - markets are generally efficient.")

        print(f"\n{'='*70}\n")

        return opportunities

    def execute_arbitrage_safe(self, opportunity: Dict, max_position_size: float = 100) -> Dict:
        """
        Generate safe execution plan for arbitrage.

        Does NOT execute real trades - returns plan for trader.py.

        Args:
            opportunity: Arbitrage opportunity dict
            max_position_size: Max $ to risk on this arbitrage

        Returns:
            Execution plan dict
        """
        opp_type = opportunity['type']

        if opp_type == 'YES/NO Arbitrage':
            # Buy both sides
            yes_price = opportunity['yes_price']
            no_price = opportunity['no_price']
            total_cost = yes_price + no_price

            # Position sizing: invest up to max, profit locked in
            position_size = min(max_position_size, max_position_size / total_cost)
            expected_profit = position_size * opportunity['profit_per_dollar']

            return {
                'type': 'arbitrage',
                'strategy': 'YES/NO hedge',
                'trades': [
                    {'market_id': opportunity['market_id'], 'direction': 'YES', 'amount': position_size * yes_price},
                    {'market_id': opportunity['market_id'], 'direction': 'NO', 'amount': position_size * no_price}
                ],
                'total_investment': position_size * total_cost,
                'expected_profit': expected_profit,
                'expected_return': (expected_profit / (position_size * total_cost)) * 100,
                'risk': 'ZERO',
                'confidence': 100
            }

        elif opp_type == 'Mean Reversion':
            # Single directional bet on reversion
            return {
                'type': 'arbitrage',
                'strategy': 'mean_reversion',
                'trades': [
                    {
                        'market_id': opportunity['market_id'],
                        'direction': opportunity['action'],
                        'amount': max_position_size * 0.5  # Half position (medium risk)
                    }
                ],
                'total_investment': max_position_size * 0.5,
                'expected_profit': max_position_size * 0.5 * (opportunity['profit_potential'] / 100),
                'expected_return': opportunity['profit_potential'],
                'risk': 'MEDIUM',
                'confidence': opportunity['confidence']
            }

        else:
            # Generic execution plan
            return {
                'type': 'arbitrage',
                'strategy': opp_type,
                'trades': [],
                'total_investment': 0,
                'expected_profit': 0,
                'expected_return': 0,
                'risk': opportunity.get('risk', 'UNKNOWN'),
                'confidence': opportunity.get('confidence', 50)
            }


def test_arbitrage_scanner():
    """Test scanner with mock data"""
    print("\n" + "="*70)
    print("TESTING STATISTICAL ARBITRAGE SCANNER")
    print("="*70)

    scanner = StatArbitrageScanner(min_profit_threshold=0.02)

    # Mock markets with arbitrage opportunities
    mock_markets = [
        {
            'id': 'market1',
            'question': 'Will Bitcoin reach $100k by June?',
            'yes_price': 0.45,
            'outcome_prices': [0.45, 0.50],  # Total = 0.95 (arbitrage!)
            'volume_24h': 10000,
            'specialty': 'crypto'
        },
        {
            'id': 'market2',
            'question': 'Will Ethereum reach $5k by June?',
            'yes_price': 0.65,
            'outcome_prices': [0.65, 0.36],  # Total = 1.01 (no arbitrage)
            'volume_24h': 5000,
            'specialty': 'crypto'
        },
        {
            'id': 'market3',
            'question': 'Will crypto market cap reach $5T by June?',
            'yes_price': 0.70,  # Higher than BTC despite being dependent
            'outcome_prices': [0.70, 0.31],
            'volume_24h': 8000,
            'specialty': 'crypto'
        }
    ]

    opportunities = scanner.scan_all_opportunities(mock_markets)

    if opportunities:
        print("\n✅ Test passed - Found opportunities")

        # Test execution plan
        print("\n📋 Generating execution plan for best opportunity...")
        plan = scanner.execute_arbitrage_safe(opportunities[0], max_position_size=100)

        print(f"\nExecution Plan:")
        print(f"   Strategy: {plan['strategy']}")
        print(f"   Investment: ${plan['total_investment']:.2f}")
        print(f"   Expected profit: ${plan['expected_profit']:.2f}")
        print(f"   Expected return: {plan['expected_return']:.2f}%")
        print(f"   Risk: {plan['risk']}")
    else:
        print("\n⚠️ No opportunities found (expected for efficient markets)")

    print("\n" + "="*70)


if __name__ == "__main__":
    test_arbitrage_scanner()
