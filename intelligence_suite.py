"""
FULL INTELLIGENCE SUITE - Master Integration

Combină toate componentele avansate:
1. NVIDIA Multi-Agent Debate
2. Smart Money Scraping (Twitter/Reddit)
3. Copy Trading Engine
4. Explainable AI

Usage:
    from intelligence_suite import IntelligenceSuite
    suite = IntelligenceSuite()
    result = suite.analyze_market_full(market)
"""

from nvidia_api import NvidiaAPI
from debate_system import DebateSystem
from smart_money_scraper import SmartMoneyScraper
from copy_trading import CopyTradingEngine, integrate_with_smart_money
from explainability import ExplainabilityEngine, print_explanation
from worldmonitor_intelligence import WorldMonitorIntel, integrate_worldmonitor_with_agents
from bbc_news_scraper import BBCNewsScraper, integrate_bbc_with_agents
from typing import Dict, Optional
import json


class IntelligenceSuite:
    """
    Master orchestrator pentru Full Intelligence Suite.
    """

    def __init__(self):
        print("🚀 Initializing Full Intelligence Suite...")

        self.nvidia = NvidiaAPI()
        self.debate = DebateSystem()
        self.smart_money = SmartMoneyScraper()
        self.copy_trading = CopyTradingEngine()
        self.explainability = ExplainabilityEngine()
        self.worldmonitor = WorldMonitorIntel()
        self.bbc_news = BBCNewsScraper()

        print("✅ All systems online!\n")

    def analyze_market_full(self, market: Dict, use_debate: bool = True, use_smart_money: bool = True) -> Dict:
        """
        Analiză completă cu toate sistemele.

        Args:
            market: Market data
            use_debate: Folosește multi-agent debate
            use_smart_money: Folosește smart money scraping

        Returns:
            Complete analysis dict
        """
        print("\n" + "="*70)
        print(f"🧠 FULL INTELLIGENCE ANALYSIS")
        print("="*70)
        print(f"Market: {market['question'][:60]}")
        print("="*70 + "\n")

        # Phase 0: External Intelligence (World Monitor + BBC News)
        worldmonitor_data = None
        bbc_news_data = None

        print("📊 Phase 0: External Intelligence Gathering")
        print("-" * 70)

        worldmonitor_data = self.worldmonitor.get_geopolitical_context(market['question'])
        bbc_news_data = self.bbc_news.get_relevant_news(market['question'])

        # Phase 1: Smart Money Intelligence
        smart_money_data = None
        if use_smart_money:
            print("\n📊 Phase 1: Smart Money Intelligence")
            print("-" * 70)
            smart_money_data = self.smart_money.aggregate_intelligence(market['question'])

        # Phase 2: NVIDIA Multi-Agent Debate
        debate_result = None
        if use_debate:
            print("\n📊 Phase 2: Multi-Agent Debate (NVIDIA)")
            print("-" * 70)

            # Build context from all intelligence sources
            context = ""

            # World Monitor context
            if worldmonitor_data and worldmonitor_data.get('relevant'):
                context += integrate_worldmonitor_with_agents(market, self.worldmonitor)

            # BBC News context
            if bbc_news_data and bbc_news_data.get('relevant'):
                context += integrate_bbc_with_agents(market, self.bbc_news)

            # Smart Money context
            if smart_money_data:
                sentiment = smart_money_data['aggregate_sentiment']
                context += f"\n💰 Smart Money Sentiment: {sentiment['label']} ({sentiment['score']:.2f})\n"
                if smart_money_data.get('copy_trading_signals'):
                    context += f"Copy signals: {len(smart_money_data['copy_trading_signals'])} verified traders\n"

            debate_result = self.debate.run_debate(market, context)

        # Phase 3: Copy Trading Signals
        copy_recommendations = []
        if use_smart_money and smart_money_data:
            print("\n📊 Phase 3: Copy Trading Analysis")
            print("-" * 70)
            copy_recommendations = integrate_with_smart_money(self.copy_trading, smart_money_data)

            if copy_recommendations:
                print(f"✅ {len(copy_recommendations)} copy trading signals found")
            else:
                print("ℹ️ No eligible copy trading signals")

        # Phase 4: Final Decision Synthesis
        print("\n📊 Phase 4: Final Decision Synthesis")
        print("-" * 70)

        final_decision = self._synthesize_final_decision(
            market,
            debate_result,
            smart_money_data,
            copy_recommendations
        )

        # Phase 5: Explainability
        print("\n📊 Phase 5: Generate Explanation")
        print("-" * 70)

        explanation = self.explainability.explain_decision(final_decision)

        # Combine everything
        full_result = {
            'market': market,
            'worldmonitor': worldmonitor_data,
            'bbc_news': bbc_news_data,
            'smart_money': smart_money_data,
            'debate': debate_result,
            'copy_signals': copy_recommendations,
            'final_decision': final_decision,
            'explanation': explanation
        }

        # Print explanation
        print_explanation(explanation)

        return full_result

    def _synthesize_final_decision(self,
                                   market: Dict,
                                   debate_result: Optional[Dict],
                                   smart_money_data: Optional[Dict],
                                   copy_recommendations: list) -> Dict:
        """
        Sintetizează decizia finală din toate sursele.

        Priority:
        1. Copy signals from verified traders (highest trust)
        2. Debate consensus
        3. Smart money aggregate sentiment
        """

        # Default decision
        decision = {
            'decision': 'SKIP',
            'confidence_score': 0,
            'estimated_probability': 0.5,
            'bet_size_percent': 0,
            'reasoning': "Insufficient data for decision",
            'agent_reports': {},
            'kelly_analysis': {},
            'smart_money': smart_money_data
        }

        # Priority 1: Copy trading signals (highest confidence)
        if copy_recommendations:
            positions = [r['position'] for r in copy_recommendations]
            if positions.count('YES') > positions.count('NO'):
                decision['decision'] = 'YES'
                decision['confidence_score'] = 85
                decision['reasoning'] = f"Following {len(copy_recommendations)} verified traders on YES"
            elif positions.count('NO') > positions.count('YES'):
                decision['decision'] = 'NO'
                decision['confidence_score'] = 85
                decision['reasoning'] = f"Following {len(copy_recommendations)} verified traders on NO"

            print(f"✅ Decision from copy trading: {decision['decision']}")
            return decision

        # Priority 2: Debate result
        if debate_result and debate_result.get('decision') != 'SKIP':
            decision = {
                **debate_result,
                'smart_money': smart_money_data,
                'reasoning': f"Debate consensus: {debate_result.get('reasoning', 'N/A')}"
            }

            print(f"✅ Decision from debate: {decision['decision']}")
            return decision

        # Priority 3: Smart money sentiment
        if smart_money_data:
            sentiment = smart_money_data['aggregate_sentiment']

            if sentiment['score'] > 0.3:
                decision['decision'] = 'YES'
                decision['confidence_score'] = int(sentiment['score'] * 100)
                decision['reasoning'] = f"Strong smart money bullish sentiment: {sentiment['label']}"
            elif sentiment['score'] < -0.3:
                decision['decision'] = 'NO'
                decision['confidence_score'] = int(abs(sentiment['score']) * 100)
                decision['reasoning'] = f"Strong smart money bearish sentiment: {sentiment['label']}"

            print(f"✅ Decision from smart money: {decision['decision']}")
            return decision

        print(f"⚠️ No strong signals, defaulting to SKIP")
        return decision

    def quick_analysis(self, market: Dict) -> Dict:
        """
        Quick analysis (doar NVIDIA debate, fără scraping).

        Args:
            market: Market data

        Returns:
            Analysis result
        """
        return self.analyze_market_full(market, use_debate=True, use_smart_money=False)


# ============================================
# CLI INTERFACE
# ============================================

def main():
    """CLI interface pentru Intelligence Suite."""
    import argparse

    parser = argparse.ArgumentParser(description='Full Intelligence Suite Analysis')
    parser.add_argument('--question', type=str, help='Market question to analyze')
    parser.add_argument('--yes-price', type=float, default=0.5, help='Current YES price')
    parser.add_argument('--volume', type=float, default=100000, help='24h volume')
    parser.add_argument('--quick', action='store_true', help='Quick analysis (no scraping)')
    parser.add_argument('--no-debate', action='store_true', help='Skip debate')

    args = parser.parse_args()

    if not args.question:
        print("⚠️ Please provide --question")
        return

    # Build market dict
    market = {
        'question': args.question,
        'yes_price': args.yes_price,
        'volume_24h': args.volume
    }

    # Initialize suite
    suite = IntelligenceSuite()

    # Run analysis
    if args.quick:
        result = suite.quick_analysis(market)
    else:
        result = suite.analyze_market_full(
            market,
            use_debate=not args.no_debate,
            use_smart_money=True
        )

    # Save result
    output_file = f"intelligence_report_{market['question'][:30].replace(' ', '_')}.json"
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2, default=str)

    print(f"\n💾 Report saved to: {output_file}")


if __name__ == "__main__":
    main()
