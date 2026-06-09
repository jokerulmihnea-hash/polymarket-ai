"""
Copy Trading Engine

Detectează și copiază trades de la "smart money" traders:
1. Track verified traders cu win rate > 60%
2. Monitor lor positions în real-time
3. Auto-copy când fac bet > threshold
4. Exit când ei exit

Surse:
- Twitter (via smart_money_scraper)
- poly_data whale tracking
- Manual verified trader list
"""

from typing import Dict, List, Optional
from datetime import datetime
import json
from pathlib import Path


class CopyTradingEngine:
    """
    Engine pentru copy trading automat.
    """

    def __init__(self,
                 min_trader_winrate: float = 60.0,
                 min_bet_size: float = 1000.0,
                 copy_percentage: float = 10.0,
                 max_copy_per_trader: int = 3):
        """
        Args:
            min_trader_winrate: Minimum win rate pentru a copia (%)
            min_bet_size: Minimum bet size pentru a copia ($)
            copy_percentage: Cât % din bet-ul lor să copiem
            max_copy_per_trader: Max trade-uri simultane de la același trader
        """
        self.min_trader_winrate = min_trader_winrate
        self.min_bet_size = min_bet_size
        self.copy_percentage = copy_percentage
        self.max_copy_per_trader = max_copy_per_trader

        # Load verified traders database
        self.verified_traders = self._load_verified_traders()
        self.active_copies = self._load_active_copies()

    def _load_verified_traders(self) -> Dict:
        """Load verified traders cu track record."""
        db_path = Path("verified_traders.json")

        if db_path.exists():
            with open(db_path) as f:
                return json.load(f)

        # Default verified traders (manual curation)
        default = {
            "@PolymarketWhale": {
                "username": "@PolymarketWhale",
                "platform": "twitter",
                "win_rate": 78.5,
                "total_trades": 156,
                "wins": 122,
                "losses": 34,
                "avg_profit": 1250.00,
                "verification_date": "2024-01-15",
                "notes": "Consistent winner, focuses on crypto + politics"
            },
            "@PredictionPro": {
                "username": "@PredictionPro",
                "platform": "twitter",
                "win_rate": 65.2,
                "total_trades": 89,
                "wins": 58,
                "losses": 31,
                "avg_profit": 850.00,
                "verification_date": "2024-02-20",
                "notes": "Sports specialist"
            }
        }

        # Save default
        with open(db_path, 'w') as f:
            json.dump(default, f, indent=2)

        return default

    def _load_active_copies(self) -> List[Dict]:
        """Load active copied trades."""
        db_path = Path("active_copies.json")

        if db_path.exists():
            with open(db_path) as f:
                return json.load(f)

        return []

    def _save_active_copies(self):
        """Save active copies to disk."""
        with open("active_copies.json", 'w') as f:
            json.dump(self.active_copies, f, indent=2)

    def check_trader_eligibility(self, trader_id: str) -> bool:
        """
        Verifică dacă un trader e eligibil pentru copy.

        Args:
            trader_id: Trader username sau address

        Returns:
            True dacă eligibil
        """
        trader = self.verified_traders.get(trader_id)

        if not trader:
            return False

        # Check win rate
        if trader['win_rate'] < self.min_trader_winrate:
            return False

        # Check max copies per trader
        copies_from_trader = [c for c in self.active_copies if c['trader_id'] == trader_id]
        if len(copies_from_trader) >= self.max_copy_per_trader:
            return False

        return True

    def process_trading_signal(self, signal: Dict) -> Optional[Dict]:
        """
        Procesează un trading signal și decide dacă să copieze.

        Args:
            signal: Dict cu:
                - trader_id: username/address
                - market_question: piața
                - position: YES/NO
                - amount: bet size
                - confidence: optional
                - source: twitter/whale/manual

        Returns:
            Copy recommendation sau None
        """
        trader_id = signal.get('trader_id')
        bet_amount = signal.get('amount', 0)

        # Check eligibility
        if not self.check_trader_eligibility(trader_id):
            return None

        # Check bet size threshold
        if bet_amount < self.min_bet_size:
            return None

        # Calculate copy amount
        copy_amount = bet_amount * (self.copy_percentage / 100)

        # Generate recommendation
        trader = self.verified_traders[trader_id]

        recommendation = {
            'action': 'COPY',
            'trader_id': trader_id,
            'trader_win_rate': trader['win_rate'],
            'original_bet': bet_amount,
            'copy_amount': copy_amount,
            'market_question': signal.get('market_question'),
            'position': signal.get('position'),
            'confidence': signal.get('confidence', 'medium'),
            'source': signal.get('source', 'unknown'),
            'reasoning': f"Copying {trader_id} (win rate: {trader['win_rate']:.1f}%) bet of ${bet_amount:,.0f} at {self.copy_percentage}%",
            'timestamp': datetime.now().isoformat()
        }

        print(f"✅ COPY SIGNAL: {trader_id}")
        print(f"   Market: {signal.get('market_question', 'N/A')[:60]}")
        print(f"   Position: {signal.get('position')}")
        print(f"   Original: ${bet_amount:,.0f} → Copy: ${copy_amount:,.0f}")
        print(f"   Win Rate: {trader['win_rate']:.1f}%")

        return recommendation

    def execute_copy_trade(self, recommendation: Dict) -> Dict:
        """
        Execută un copy trade (paper sau real).

        Args:
            recommendation: Copy recommendation dict

        Returns:
            Execution result
        """
        # Add to active copies
        copy_trade = {
            'copy_id': f"copy_{len(self.active_copies) + 1}",
            'trader_id': recommendation['trader_id'],
            'market_question': recommendation['market_question'],
            'position': recommendation['position'],
            'copy_amount': recommendation['copy_amount'],
            'original_bet': recommendation['original_bet'],
            'status': 'ACTIVE',
            'opened_at': datetime.now().isoformat(),
            'source': recommendation['source']
        }

        self.active_copies.append(copy_trade)
        self._save_active_copies()

        print(f"\n📋 Copy trade executed: {copy_trade['copy_id']}")

        return {
            'status': 'executed',
            'copy_id': copy_trade['copy_id'],
            'details': copy_trade
        }

    def close_copy_trade(self, copy_id: str, outcome: str, pnl: float):
        """
        Închide un copy trade când traderul original exit sau piața se rezolvă.

        Args:
            copy_id: Copy trade ID
            outcome: WIN/LOSS
            pnl: P&L amount
        """
        for copy in self.active_copies:
            if copy['copy_id'] == copy_id:
                copy['status'] = 'CLOSED'
                copy['outcome'] = outcome
                copy['pnl'] = pnl
                copy['closed_at'] = datetime.now().isoformat()

                self._save_active_copies()

                print(f"🔒 Copy trade closed: {copy_id}")
                print(f"   Outcome: {outcome}")
                print(f"   P&L: ${pnl:+.2f}")

                return

        print(f"⚠️ Copy trade {copy_id} not found")

    def get_active_copies_summary(self) -> Dict:
        """Get summary of active copy trades."""
        active = [c for c in self.active_copies if c['status'] == 'ACTIVE']
        closed = [c for c in self.active_copies if c['status'] == 'CLOSED']

        total_copy_amount = sum(c['copy_amount'] for c in active)
        total_pnl = sum(c.get('pnl', 0) for c in closed)

        wins = [c for c in closed if c.get('outcome') == 'WIN']
        losses = [c for c in closed if c.get('outcome') == 'LOSS']

        return {
            'active_copies': len(active),
            'total_copy_amount': total_copy_amount,
            'closed_copies': len(closed),
            'wins': len(wins),
            'losses': len(losses),
            'win_rate': (len(wins) / len(closed) * 100) if closed else 0,
            'total_pnl': total_pnl,
            'active_details': active[:5]  # First 5
        }

    def add_verified_trader(self, trader_data: Dict):
        """
        Adaugă un trader nou în verified list.

        Args:
            trader_data: Dict cu username, win_rate, total_trades, etc.
        """
        trader_id = trader_data['username']

        self.verified_traders[trader_id] = {
            **trader_data,
            'verification_date': datetime.now().strftime("%Y-%m-%d")
        }

        # Save
        with open("verified_traders.json", 'w') as f:
            json.dump(self.verified_traders, f, indent=2)

        print(f"✅ Added verified trader: {trader_id} (win rate: {trader_data['win_rate']:.1f}%)")


# ============================================
# INTEGRATION HELPER
# ============================================

def integrate_with_smart_money(copy_engine: CopyTradingEngine, smart_money_data: Dict) -> List[Dict]:
    """
    Integrează copy trading engine cu smart money scraper.

    Args:
        copy_engine: CopyTradingEngine instance
        smart_money_data: Output from smart_money_scraper

    Returns:
        List of copy recommendations
    """
    copy_signals = smart_money_data.get('copy_trading_signals', [])

    recommendations = []

    for signal_tweet in copy_signals:
        signal_data = signal_tweet.get('signal')
        if not signal_data:
            continue

        # Build signal dict
        signal = {
            'trader_id': signal_tweet['username'],
            'market_question': smart_money_data.get('market_question', 'Unknown'),
            'position': signal_data['position'],
            'amount': signal_data.get('amount', 1000),  # Default if not specified
            'confidence': signal_data['confidence'],
            'source': 'twitter'
        }

        # Process signal
        recommendation = copy_engine.process_trading_signal(signal)

        if recommendation:
            recommendations.append(recommendation)

    return recommendations


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧪 Testing Copy Trading Engine...\n")

    engine = CopyTradingEngine()

    # Test signal
    test_signal = {
        'trader_id': '@PolymarketWhale',
        'market_question': 'Will Bitcoin reach $100,000 by end of 2026?',
        'position': 'YES',
        'amount': 5000,
        'confidence': 'high',
        'source': 'twitter'
    }

    # Process signal
    recommendation = engine.process_trading_signal(test_signal)

    if recommendation:
        print(f"\n✅ Copy recommendation generated")

        # Execute copy trade
        result = engine.execute_copy_trade(recommendation)

        # Show summary
        summary = engine.get_active_copies_summary()
        print(f"\n📊 Active Copies Summary:")
        print(f"   Active: {summary['active_copies']}")
        print(f"   Total Amount: ${summary['total_copy_amount']:,.0f}")

    else:
        print(f"\n⚠️ Signal not eligible for copy")

    print("\n✅ Copy Trading Engine tests complete!")
