"""
NVIDIA Quant Agent - Bayesian Analysis + Expected Value

Al 6-lea agent în Ruflo V3 swarm pentru analiză cantitativă pură:
- Bayesian probability updates
- Expected Value calculation
- Market efficiency assessment
- Game theory analysis
- Mathematical edge calculation

Usage:
    from quant_agent import run_quant_agent
    result = run_quant_agent(market, news_report, stats_report)
"""

import os
from dotenv import load_dotenv
from agents import nvidia_client, NVIDIA_AVAILABLE, parse_json

load_dotenv()


def run_quant_agent(market, news_report=None, stats_report=None):
    """
    NVIDIA Quant Agent - Pure quantitative analysis.

    Args:
        market: Market data dict
        news_report: Optional news agent output for Bayesian updates
        stats_report: Optional stats agent output for priors

    Returns:
        Dict with Bayesian probability, expected value, edge, game theory analysis
    """
    if not NVIDIA_AVAILABLE:
        print(f"   ⚠️ NVIDIA API unavailable - Quant Agent skipped")
        return {
            "bayesian_probability": market['yes_price'],
            "expected_value": 0.0,
            "mathematical_edge": 0.0,
            "confidence": 0,
            "reasoning": "NVIDIA API not available"
        }

    try:
        # Check if nvidia_client is actually available
        if nvidia_client is None:
            print(f"   ⚠️ NVIDIA client not initialized - Quant Agent skipped")
            return {
                "bayesian_probability": market['yes_price'],
                "expected_value": 0.0,
                "mathematical_edge": 0.0,
                "confidence": 0,
                "reasoning": "NVIDIA client not initialized"
            }

        # Extract priors from other agents
        prior_prob = market['yes_price']  # Market prior

        # Bayesian updates from news sentiment
        news_likelihood = 1.0
        if news_report:
            sentiment = news_report.get('sentiment', 'neutral')
            if sentiment == 'positive':
                news_likelihood = 1.2
            elif sentiment == 'negative':
                news_likelihood = 0.8

        # Statistical evidence
        stats_prob = prior_prob
        if stats_report:
            stats_prob = stats_report.get('estimated_probability', prior_prob)

        prompt = f"""You are a quantitative analyst specializing in Bayesian reasoning and game theory.

Market: {market['question']}
Current Market Price (Prior): {market['yes_price']} ({market['yes_price']*100:.1f}% implied probability)
Volume 24h: ${market['volume_24h']:,.0f}

TASK: Provide PURE MATHEMATICAL analysis using:

1. **Bayesian Probability Update**
   - Prior: Market price = {prior_prob:.3f}
   - Likelihood from news: {news_likelihood:.2f}x
   - Statistical estimate: {stats_prob:.3f}
   - Calculate posterior probability using Bayes' theorem

2. **Expected Value (EV) Calculation**
   - EV = (Probability × Payout) - Cost
   - For YES bet: EV = (P(YES) × $1.00) - ${market['yes_price']:.2f}
   - For NO bet: EV = (P(NO) × $1.00) - ${1-market['yes_price']:.2f}

3. **Mathematical Edge**
   - Edge = |Your probability - Market price|
   - Positive edge = Market mispricing = Opportunity

4. **Market Efficiency Assessment**
   - Is this market efficiently priced?
   - Bid-ask spread implications
   - Volume/liquidity analysis

5. **Game Theory**
   - Are other traders informed or noise traders?
   - Potential adverse selection
   - Optimal bet sizing given information asymmetry

Respond ONLY in JSON:
{{
    "bayesian_probability": 0.0-1.0,
    "expected_value_yes": -1.0 to 1.0,
    "expected_value_no": -1.0 to 1.0,
    "mathematical_edge": -1.0 to 1.0,
    "best_bet": "YES/NO/SKIP",
    "market_efficiency": "efficient/mispriced/uncertain",
    "confidence": 0-100,
    "reasoning": "concise mathematical justification"
}}

Focus on MATHEMATICS, not qualitative factors. Pure quant analysis.
"""

        response = nvidia_client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",  # Correct NVIDIA model path
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,  # Low temp for mathematical reasoning
            max_tokens=800
        )

        result = parse_json(
            response.choices[0].message.content,
            required_fields=["bayesian_probability", "expected_value_yes", "mathematical_edge", "best_bet"]
        )

        if result:
            print(f"   🔢 NVIDIA Quant: bayesian_p={result.get('bayesian_probability', 0):.3f} edge={result.get('mathematical_edge', 0):+.3f} EV={result.get('expected_value_yes', 0):+.3f}")
            return result
        else:
            # Fallback
            return {
                "bayesian_probability": prior_prob,
                "expected_value_yes": 0.0,
                "expected_value_no": 0.0,
                "mathematical_edge": 0.0,
                "best_bet": "SKIP",
                "market_efficiency": "uncertain",
                "confidence": 0,
                "reasoning": "Failed to parse quantitative analysis"
            }

    except Exception as e:
        print(f"   ⚠️ Quant Agent error: {e}")
        return {
            "bayesian_probability": market['yes_price'],
            "expected_value_yes": 0.0,
            "expected_value_no": 0.0,
            "mathematical_edge": 0.0,
            "best_bet": "SKIP",
            "market_efficiency": "uncertain",
            "confidence": 0,
            "reasoning": f"Error: {str(e)}"
        }


if __name__ == "__main__":
    # Test
    print("🔢 Testing NVIDIA Quant Agent...\n")

    test_market = {
        'id': 'test-123',
        'question': 'Will Bitcoin reach $100k by June 2026?',
        'yes_price': 0.65,
        'volume_24h': 500000,
        'specialty': 'crypto'
    }

    test_news = {
        'sentiment': 'positive',
        'confidence': 75
    }

    test_stats = {
        'estimated_probability': 0.68,
        'confidence': 80
    }

    result = run_quant_agent(test_market, test_news, test_stats)

    print("\n📊 Quant Analysis:")
    print(f"   Bayesian Probability: {result['bayesian_probability']:.3f}")
    print(f"   Expected Value (YES): {result['expected_value_yes']:+.3f}")
    print(f"   Mathematical Edge: {result['mathematical_edge']:+.3f}")
    print(f"   Best Bet: {result['best_bet']}")
    print(f"   Market Efficiency: {result['market_efficiency']}")
    print(f"   Reasoning: {result['reasoning']}")
