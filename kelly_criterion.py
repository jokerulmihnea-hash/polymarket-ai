"""
Kelly Criterion - Bet Sizing Optimal pentru Polymarket AI

Calculează sizing-ul matematic optim pentru fiecare trade bazat pe:
- Edge-ul estimat (diferența dintre probabilitatea reală și prețul pieței)
- Probabilitatea de câștig estimată de agenți
- Bankroll-ul curent

Formula Kelly: f* = (bp - q) / b
unde:
- f* = fracțiune optimă din bankroll
- b = odds (payout ratio)
- p = probabilitatea de câștig
- q = probabilitatea de pierdere (1-p)

Variante implementate:
1. Full Kelly - sizing optim teoretic (volatil)
2. Half Kelly - 50% din Full Kelly (mai conservator, recomandat)
3. Quarter Kelly - 25% din Full Kelly (foarte conservator)

Safeguards:
- Cap la maximum bet size (ex: 10% din bankroll)
- Floor la minimum bet size (ex: 1% din bankroll)
- Zero betting când Kelly e negativ (no edge)
"""

from typing import Dict, Optional


class KellyCriterion:
    """
    Calculează bet sizing optim folosind Kelly Criterion.
    """

    def __init__(self,
                 fraction: float = 0.5,  # Half Kelly (recomandat)
                 max_bet_percent: float = 10.0,
                 min_bet_percent: float = 1.0):
        """
        Args:
            fraction: fracțiune din Kelly (0.5 = Half Kelly, 1.0 = Full Kelly)
            max_bet_percent: cap maxim pentru bet sizing (% din bankroll)
            min_bet_percent: floor minim pentru bet sizing (% din bankroll)
        """
        self.fraction = fraction
        self.max_bet_percent = max_bet_percent
        self.min_bet_percent = min_bet_percent

    def calculate_kelly_bet(self,
                           win_probability: float,
                           market_price: float,
                           bankroll: float,
                           direction: str = "YES") -> Dict:
        """
        Calculează sizing-ul optimal Kelly pentru un trade.

        Args:
            win_probability: probabilitatea estimată de câștig (0.0-1.0)
            market_price: prețul curent din piață (0.0-1.0)
            bankroll: capitalul curent disponibil
            direction: "YES" sau "NO"

        Returns:
            Dict cu:
            - kelly_fraction: fracțiunea Kelly brută
            - recommended_bet_percent: sizing recomandat (%)
            - recommended_bet_amount: suma recomandată ($)
            - edge: edge-ul estimat
            - has_edge: True dacă există edge pozitiv
            - kelly_type: "Full", "Half", sau "Quarter"
        """
        # Calculează odds (payout ratio)
        # În Polymarket: dacă cumperi YES la 0.6, câștigi 1/0.6 - 1 = 0.667 (66.7%)
        if direction == "YES":
            entry_price = market_price
        else:
            entry_price = 1 - market_price

        # Evită diviziune la zero
        if entry_price <= 0 or entry_price >= 1:
            return self._no_bet_result()

        # Odds primite (b)
        b = (1 / entry_price) - 1

        # Probabilități
        p = win_probability  # probabilitatea de câștig
        q = 1 - p           # probabilitatea de pierdere

        # Formula Kelly: f* = (bp - q) / b
        kelly_fraction_raw = (b * p - q) / b

        # Edge-ul nostru
        edge = win_probability - entry_price

        # Verifică dacă avem edge pozitiv
        if kelly_fraction_raw <= 0 or edge <= 0:
            return self._no_bet_result()

        # Aplică fracțiunea (Half Kelly, Quarter Kelly, etc.)
        kelly_fraction_adjusted = kelly_fraction_raw * self.fraction

        # Convertește în procent
        kelly_percent = kelly_fraction_adjusted * 100

        # Aplică cap și floor
        recommended_percent = max(
            self.min_bet_percent,
            min(kelly_percent, self.max_bet_percent)
        )

        # Calculează suma în $
        recommended_amount = bankroll * (recommended_percent / 100)

        # Determină tipul Kelly
        kelly_type = "Full Kelly" if self.fraction >= 0.9 else \
                     "Half Kelly" if self.fraction >= 0.4 else \
                     "Quarter Kelly"

        return {
            'kelly_fraction_raw': kelly_fraction_raw,
            'kelly_fraction_adjusted': kelly_fraction_adjusted,
            'kelly_percent': kelly_percent,
            'recommended_bet_percent': recommended_percent,
            'recommended_bet_amount': recommended_amount,
            'edge': edge,
            'has_edge': True,
            'kelly_type': kelly_type,
            'capped': kelly_percent > self.max_bet_percent,
            'floored': kelly_percent < self.min_bet_percent,
            'odds': b,
            'win_probability': win_probability,
            'market_price': entry_price
        }

    def _no_bet_result(self) -> Dict:
        """Returnează rezultat pentru situații fără bet."""
        return {
            'kelly_fraction_raw': 0.0,
            'kelly_fraction_adjusted': 0.0,
            'kelly_percent': 0.0,
            'recommended_bet_percent': 0.0,
            'recommended_bet_amount': 0.0,
            'edge': 0.0,
            'has_edge': False,
            'kelly_type': 'No Bet',
            'capped': False,
            'floored': False,
            'odds': 0.0,
            'win_probability': 0.0,
            'market_price': 0.0
        }

    def compare_kelly_variants(self,
                              win_probability: float,
                              market_price: float,
                              bankroll: float,
                              direction: str = "YES") -> Dict:
        """
        Compară Full Kelly, Half Kelly, Quarter Kelly pentru educație.
        """
        results = {}

        for name, fraction in [("Full Kelly", 1.0), ("Half Kelly", 0.5), ("Quarter Kelly", 0.25)]:
            kelly = KellyCriterion(
                fraction=fraction,
                max_bet_percent=self.max_bet_percent,
                min_bet_percent=self.min_bet_percent
            )
            result = kelly.calculate_kelly_bet(win_probability, market_price, bankroll, direction)
            results[name] = result

        return results


def integrate_kelly_with_decision(decision: Dict, market: Dict, bankroll: float) -> Dict:
    """
    Integrează Kelly Criterion cu decizia unui agent.

    Args:
        decision: decizia agentului (din orchestrator)
        market: informații despre piață
        bankroll: capitalul curent

    Returns:
        Dict cu sizing Kelly recomandat + comparație cu sizing-ul original
    """
    # Extrage parametrii
    estimated_prob = decision.get('estimated_probability', 0.5)
    direction = decision.get('decision', 'SKIP')
    market_price = market.get('yes_price', 0.5)

    if direction == 'SKIP':
        return {
            'kelly_recommendation': 'SKIP',
            'original_bet_percent': 0,
            'kelly_bet_percent': 0,
            'reason': 'Agent decided to SKIP'
        }

    # Calculează Kelly (Half Kelly recomandat)
    kelly = KellyCriterion(fraction=0.5, max_bet_percent=10.0, min_bet_percent=1.0)
    kelly_result = kelly.calculate_kelly_bet(
        win_probability=estimated_prob,
        market_price=market_price,
        bankroll=bankroll,
        direction=direction
    )

    # Compară cu sizing-ul original al agentului
    original_bet_percent = decision.get('bet_size_percent', 0)

    return {
        'kelly_recommendation': 'BET' if kelly_result['has_edge'] else 'SKIP',
        'original_bet_percent': original_bet_percent,
        'kelly_bet_percent': kelly_result['recommended_bet_percent'],
        'kelly_bet_amount': kelly_result['recommended_bet_amount'],
        'edge': kelly_result['edge'],
        'has_edge': kelly_result['has_edge'],
        'kelly_type': kelly_result['kelly_type'],
        'difference_percent': kelly_result['recommended_bet_percent'] - original_bet_percent,
        'kelly_more_aggressive': kelly_result['recommended_bet_percent'] > original_bet_percent,
        'capped': kelly_result['capped'],
        'floored': kelly_result['floored'],
        'full_kelly_result': kelly_result
    }


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧪 Testing Kelly Criterion Bet Sizing...\n")

    # Test 1: Situație cu edge pozitiv
    print("--- Test 1: Positive Edge (60% win prob, 45% market price) ---")
    kelly = KellyCriterion(fraction=0.5)  # Half Kelly
    result = kelly.calculate_kelly_bet(
        win_probability=0.60,
        market_price=0.45,
        bankroll=1000.0,
        direction="YES"
    )

    print(f"✅ Has Edge: {result['has_edge']}")
    print(f"   Edge: {result['edge']*100:.2f}%")
    print(f"   Raw Kelly: {result['kelly_fraction_raw']*100:.2f}%")
    print(f"   {result['kelly_type']}: {result['kelly_percent']:.2f}%")
    print(f"   Recommended: {result['recommended_bet_percent']:.2f}% (${result['recommended_bet_amount']:.2f})")
    print(f"   Capped: {result['capped']}, Floored: {result['floored']}")

    # Test 2: Comparație Kelly variants
    print("\n--- Test 2: Kelly Variants Comparison ---")
    variants = kelly.compare_kelly_variants(0.65, 0.50, 1000.0, "YES")
    for name, res in variants.items():
        print(f"{name:15s}: {res['recommended_bet_percent']:5.2f}% (${res['recommended_bet_amount']:6.2f})")

    # Test 3: No edge
    print("\n--- Test 3: No Edge (40% win prob, 50% market price) ---")
    result = kelly.calculate_kelly_bet(0.40, 0.50, 1000.0, "YES")
    print(f"❌ Has Edge: {result['has_edge']}")
    print(f"   Edge: {result['edge']*100:.2f}%")
    print(f"   Recommended: SKIP")

    # Test 4: Integration cu decizie agent
    print("\n--- Test 4: Integration with Agent Decision ---")
    mock_decision = {
        'decision': 'YES',
        'confidence_score': 75,
        'bet_size_percent': 5,
        'estimated_probability': 0.68
    }
    mock_market = {
        'yes_price': 0.55
    }

    integration = integrate_kelly_with_decision(mock_decision, mock_market, 1000.0)
    print(f"Agent sizing: {integration['original_bet_percent']:.2f}%")
    print(f"Kelly sizing: {integration['kelly_bet_percent']:.2f}%")
    print(f"Difference:   {integration['difference_percent']:+.2f}%")
    print(f"Kelly is {'MORE' if integration['kelly_more_aggressive'] else 'LESS'} aggressive")
    print(f"Edge: {integration['edge']*100:.2f}%")

    print("\n✅ Kelly Criterion tests complete!")
