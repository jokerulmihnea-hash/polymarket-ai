"""
Multi-Market Correlation Detection

Detectează când piețele sunt corelate și previne supraexpunerea.
Evită situația în care ai 5 trade-uri crypto care toate pierd simultan.

Funcționalități:
1. Detectează corelații între piețe deschise (text similarity + category overlap)
2. Calculează "true exposure" pe categorii
3. Blochează trade-uri când expunerea combinată e prea mare
4. Sugerează ce poziții să închizi pentru a face loc la un trade nou

Reguli:
- Max 3 trade-uri în aceeași categorie (crypto, politics, sports)
- Max expunere combinată: 25% din bankroll per categorie
- Corelație > 0.7 → consideră piețele identice
"""

from typing import List, Dict, Optional, Tuple
from datetime import datetime
import re
from difflib import SequenceMatcher


class CorrelationDetector:
    """
    Detectează corelații între piețe și gestionează expunerea pe categorii.
    """

    def __init__(self,
                 max_trades_per_category: int = 3,
                 max_exposure_per_category: float = 25.0,
                 correlation_threshold: float = 0.7):
        """
        Args:
            max_trades_per_category: număr maxim de trade-uri în aceeași categorie
            max_exposure_per_category: % maxim din bankroll expus per categorie
            correlation_threshold: threshold pentru a considera două piețe corelate (0-1)
        """
        self.max_trades_per_category = max_trades_per_category
        self.max_exposure_per_category = max_exposure_per_category
        self.correlation_threshold = correlation_threshold

        # Keyword mapping pentru categorii
        self.category_keywords = {
            'crypto': ['bitcoin', 'btc', 'ethereum', 'eth', 'crypto', 'solana', 'sol', 'cardano', 'ada',
                      'xrp', 'ripple', 'dogecoin', 'doge', 'blockchain', 'defi', 'nft'],
            'politics': ['president', 'election', 'congress', 'senate', 'minister', 'government',
                        'biden', 'trump', 'politics', 'vote', 'democrat', 'republican'],
            'sports': ['nba', 'nfl', 'mlb', 'nhl', 'fifa', 'world cup', 'champions league',
                      'super bowl', 'olympics', 'tennis', 'golf', 'masters', 'playoff'],
            'tech': ['apple', 'google', 'microsoft', 'tesla', 'meta', 'amazon', 'ai', 'openai',
                    'chatgpt', 'tech', 'ipo', 'acquisition'],
            'finance': ['stock', 'market', 'recession', 'inflation', 'fed', 'interest rate',
                       'gdp', 'unemployment', 's&p', 'dow jones', 'nasdaq'],
            'weather': ['hurricane', 'tornado', 'earthquake', 'flood', 'temperature', 'weather',
                       'climate', 'snow', 'rain']
        }

    def detect_category(self, question: str) -> str:
        """
        Detectează categoria unei piețe bazat pe keywords.
        """
        question_lower = question.lower()

        # Caută keywords în întrebare
        category_scores = {}
        for category, keywords in self.category_keywords.items():
            score = sum(1 for keyword in keywords if keyword in question_lower)
            if score > 0:
                category_scores[category] = score

        if category_scores:
            # Returnează categoria cu cel mai mare scor
            return max(category_scores, key=category_scores.get)

        return 'general'

    def calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculează similaritatea între două texte (0.0-1.0).
        Folosește SequenceMatcher pentru similarity ratio.
        """
        # Normalizare
        t1 = text1.lower().strip()
        t2 = text2.lower().strip()

        # Similaritate brută
        ratio = SequenceMatcher(None, t1, t2).ratio()

        # Bonus pentru keywords comune importante
        important_words = set()
        for keywords in self.category_keywords.values():
            important_words.update(keywords)

        words1 = set(t1.split())
        words2 = set(t2.split())

        common_important = (words1 & words2) & important_words
        if common_important:
            # +0.2 pentru fiecare keyword important comun (cap la +0.3)
            bonus = min(0.3, len(common_important) * 0.2)
            ratio = min(1.0, ratio + bonus)

        return ratio

    def calculate_correlation(self, market1: Dict, market2: Dict) -> float:
        """
        Calculează corelația între două piețe (0.0-1.0).

        Corelația se bazează pe:
        - Similaritatea textului întrebării
        - Overlap de categorie
        - Direcția trade-ului (YES/YES sau NO/NO = mai corelate)
        """
        # 1. Similaritate text (weight: 0.6)
        text_similarity = self.calculate_text_similarity(
            market1.get('question', ''),
            market2.get('question', '')
        )

        # 2. Overlap categorie (weight: 0.3)
        cat1 = self.detect_category(market1.get('question', ''))
        cat2 = self.detect_category(market2.get('question', ''))
        category_match = 1.0 if cat1 == cat2 else 0.0

        # 3. Direcție trade (weight: 0.1)
        dir1 = market1.get('direction', 'YES')
        dir2 = market2.get('direction', 'YES')
        direction_match = 1.0 if dir1 == dir2 else 0.5

        # Combinare weighted
        correlation = (
            text_similarity * 0.6 +
            category_match * 0.3 +
            direction_match * 0.1
        )

        return correlation

    def get_open_trades(self) -> List[Dict]:
        """
        Obține toate trade-urile deschise din database.
        """
        from memory import get_open_trades
        return get_open_trades()

    def analyze_portfolio_exposure(self, bankroll: float) -> Dict:
        """
        Analizează expunerea curentă a portofoliului.

        Returns:
            Dict cu:
            - exposure_by_category: {category: {trades: N, amount: $, percent: %}}
            - total_exposure: suma totală expusă
            - at_risk_categories: categorii aproape de limită
        """
        open_trades = self.get_open_trades()

        exposure_by_category = {}
        total_exposure = 0.0

        for trade in open_trades:
            category = self.detect_category(trade.get('market_question', ''))
            bet_amount = trade.get('bet_amount', 0)

            if category not in exposure_by_category:
                exposure_by_category[category] = {
                    'trades': 0,
                    'amount': 0.0,
                    'percent': 0.0,
                    'markets': []
                }

            exposure_by_category[category]['trades'] += 1
            exposure_by_category[category]['amount'] += bet_amount
            exposure_by_category[category]['markets'].append({
                'question': trade.get('market_question', ''),
                'amount': bet_amount,
                'direction': trade.get('direction', 'YES')
            })

            total_exposure += bet_amount

        # Calculează percentaje
        for category in exposure_by_category:
            exposure_by_category[category]['percent'] = \
                (exposure_by_category[category]['amount'] / bankroll) * 100

        # Identifică categorii at-risk
        at_risk_categories = [
            cat for cat, data in exposure_by_category.items()
            if data['percent'] > self.max_exposure_per_category * 0.8  # 80% din limită
        ]

        return {
            'exposure_by_category': exposure_by_category,
            'total_exposure': total_exposure,
            'total_exposure_percent': (total_exposure / bankroll) * 100,
            'at_risk_categories': at_risk_categories
        }

    def check_correlation_risk(self, new_market: Dict, new_bet_amount: float, bankroll: float) -> Dict:
        """
        Verifică dacă un trade nou creează risc de corelație.

        Args:
            new_market: piața nouă pe care vrem să trade
            new_bet_amount: suma pe care vrem să o pariăm
            bankroll: capitalul curent

        Returns:
            Dict cu:
            - allowed: True/False
            - reason: motivul (dacă nu e permis)
            - correlation_warnings: listă de piețe corelate
            - exposure_after_trade: expunerea după trade
        """
        open_trades = self.get_open_trades()
        new_category = self.detect_category(new_market.get('question', ''))

        # 1. Verifică numărul de trade-uri în categorie
        trades_in_category = [
            t for t in open_trades
            if self.detect_category(t.get('market_question', '')) == new_category
        ]

        if len(trades_in_category) >= self.max_trades_per_category:
            return {
                'allowed': False,
                'reason': f"Max {self.max_trades_per_category} trade-uri în categoria '{new_category}' (ai deja {len(trades_in_category)})",
                'correlation_warnings': [],
                'category': new_category,
                'existing_trades': len(trades_in_category)
            }

        # 2. Verifică expunerea totală în categorie
        category_exposure = sum(t.get('bet_amount', 0) for t in trades_in_category)
        exposure_after = category_exposure + new_bet_amount
        exposure_percent_after = (exposure_after / bankroll) * 100

        if exposure_percent_after > self.max_exposure_per_category:
            return {
                'allowed': False,
                'reason': f"Expunere prea mare în '{new_category}': {exposure_percent_after:.1f}% (limita: {self.max_exposure_per_category}%)",
                'correlation_warnings': [],
                'category': new_category,
                'exposure_before': category_exposure,
                'exposure_after': exposure_after,
                'exposure_percent_after': exposure_percent_after
            }

        # 3. Detectează piețe foarte corelate
        correlation_warnings = []
        for trade in open_trades:
            correlation = self.calculate_correlation(
                {'question': new_market.get('question', ''), 'direction': new_market.get('direction', 'YES')},
                {'question': trade.get('market_question', ''), 'direction': trade.get('direction', 'YES')}
            )

            if correlation >= self.correlation_threshold:
                correlation_warnings.append({
                    'existing_market': trade.get('market_question', ''),
                    'correlation': correlation,
                    'amount': trade.get('bet_amount', 0),
                    'direction': trade.get('direction', 'YES')
                })

        # Dacă avem corelații foarte mari (>0.9), blochează
        if any(w['correlation'] > 0.9 for w in correlation_warnings):
            return {
                'allowed': False,
                'reason': f"Piață aproape identică cu una existentă (corelație > 0.9)",
                'correlation_warnings': correlation_warnings,
                'category': new_category
            }

        # Trade permis dar cu warning-uri
        return {
            'allowed': True,
            'reason': 'OK',
            'correlation_warnings': correlation_warnings,
            'category': new_category,
            'exposure_after_trade': {
                'category_exposure': exposure_after,
                'category_percent': exposure_percent_after,
                'trades_in_category': len(trades_in_category) + 1
            }
        }

    def suggest_position_to_close(self, target_category: str) -> Optional[Dict]:
        """
        Sugerează ce poziție să închizi pentru a face loc la un trade nou.
        Alege poziția cu cel mai mic profit potențial sau cea mai mică expunere.
        """
        open_trades = self.get_open_trades()

        # Filtrează trade-uri din categoria țintă
        category_trades = [
            t for t in open_trades
            if self.detect_category(t.get('market_question', '')) == target_category
        ]

        if not category_trades:
            return None

        # Sortează după bet_amount (închide cele mai mici primele)
        category_trades.sort(key=lambda x: x.get('bet_amount', 0))

        smallest = category_trades[0]
        return {
            'market_id': smallest.get('market_id'),
            'question': smallest.get('market_question'),
            'bet_amount': smallest.get('bet_amount'),
            'direction': smallest.get('direction'),
            'reason': f"Cea mai mică expunere în categoria '{target_category}'"
        }


# ============================================
# INTEGRATION WITH MEMORY.PY
# ============================================

def get_open_trades_integration():
    """
    Adaugă în memory.py pentru a obține trade-uri deschise.
    """
    code = """
def get_open_trades():
    \"\"\"Obține toate trade-urile deschise (nerezolvate).\"\"\"
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''
        SELECT market_id, market_question, bet_amount, direction, predicted_at
        FROM predictions
        WHERE resolution IS NULL
        ORDER BY predicted_at DESC
    ''')

    rows = c.fetchall()
    conn.close()

    trades = []
    for row in rows:
        trades.append({
            'market_id': row[0],
            'market_question': row[1],
            'bet_amount': row[2],
            'direction': row[3],
            'predicted_at': row[4]
        })

    return trades
"""
    return code


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧪 Testing Correlation Detector...\n")

    detector = CorrelationDetector()

    # Test 1: Category detection
    print("--- Test 1: Category Detection ---")
    questions = [
        "Will Bitcoin reach $100k in 2026?",
        "Will Trump win the 2024 election?",
        "Will Lakers win the NBA championship?",
        "Will Apple stock hit $300?"
    ]

    for q in questions:
        category = detector.detect_category(q)
        print(f"✅ '{q[:50]}...' → {category}")

    # Test 2: Text similarity
    print("\n--- Test 2: Text Similarity ---")
    pairs = [
        ("Will Bitcoin reach $100k?", "Will BTC hit $100,000?"),
        ("Will Bitcoin reach $100k?", "Will Ethereum reach $10k?"),
        ("Will Trump win 2024?", "Will Lakers win NBA?")
    ]

    for q1, q2 in pairs:
        similarity = detector.calculate_text_similarity(q1, q2)
        print(f"✅ Similarity: {similarity:.2f}")
        print(f"   '{q1}'")
        print(f"   '{q2}'")

    # Test 3: Correlation calculation
    print("\n--- Test 3: Correlation Calculation ---")
    market1 = {
        'question': 'Will Bitcoin reach $100k in 2026?',
        'direction': 'YES'
    }
    market2 = {
        'question': 'Will BTC hit $100,000 by end of 2026?',
        'direction': 'YES'
    }
    market3 = {
        'question': 'Will Ethereum reach $10k in 2026?',
        'direction': 'YES'
    }

    corr12 = detector.calculate_correlation(market1, market2)
    corr13 = detector.calculate_correlation(market1, market3)

    print(f"✅ BTC $100k vs BTC $100k (different wording): {corr12:.2f} {'→ HIGHLY CORRELATED' if corr12 > 0.7 else ''}")
    print(f"✅ BTC $100k vs ETH $10k: {corr13:.2f} {'→ MODERATELY CORRELATED' if corr13 > 0.5 else ''}")

    print("\n✅ Correlation Detector tests complete!")
