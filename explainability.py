"""
Explainable AI (XAI) System

Explică DE CE sistemul a luat fiecare decizie prin:
1. Feature importance weights (SHAP-like)
2. Decision pathway visualization
3. Confidence breakdown per agent
4. Key deciding factors

Output: Human-readable explanation pentru fiecare trade.
"""

from typing import Dict, List, Optional
import json
from datetime import datetime


class ExplainabilityEngine:
    """
    Generează explicații clare pentru deciziile AI.
    """

    def __init__(self):
        # Feature weights (manual calibration based on system architecture)
        self.feature_weights = {
            'news_sentiment': 0.20,
            'stats_probability': 0.25,
            'memory_lessons': 0.15,
            'devils_advocate_risk': 0.10,
            'kelly_edge': 0.20,
            'smart_money_signal': 0.10
        }

    def explain_decision(self, decision_data: Dict) -> Dict:
        """
        Generează explicație completă pentru o decizie.

        Args:
            decision_data: Dict cu:
                - decision: YES/NO/SKIP
                - confidence_score: 0-100
                - agent_reports: {news, stats, memory, devils, etc.}
                - kelly_analysis: dict
                - smart_money: optional dict

        Returns:
            Explanation dict cu human-readable text
        """
        decision = decision_data.get('decision', 'SKIP')
        confidence = decision_data.get('confidence_score', 0)

        # Extract agent contributions
        contributions = self._calculate_contributions(decision_data)

        # Generate explanation text
        explanation_text = self._generate_explanation_text(decision, confidence, contributions)

        # Identify key deciding factors
        key_factors = self._identify_key_factors(contributions)

        # Decision pathway
        pathway = self._generate_decision_pathway(decision_data, contributions)

        # Risk assessment
        risk_assessment = self._assess_risks(decision_data)

        return {
            'decision': decision,
            'confidence_score': confidence,
            'explanation_text': explanation_text,
            'key_factors': key_factors,
            'contributions': contributions,
            'decision_pathway': pathway,
            'risk_assessment': risk_assessment,
            'timestamp': datetime.now().isoformat()
        }

    def _calculate_contributions(self, decision_data: Dict) -> Dict:
        """
        Calculează contribuția fiecărei componente la decizie.

        Returns:
            Dict cu contribution scores (0-100) pentru fiecare feature
        """
        agent_reports = decision_data.get('agent_reports', {})

        contributions = {}

        # News sentiment contribution
        news = agent_reports.get('news', {})
        news_confidence = news.get('confidence', 50)
        news_sentiment = 1 if news.get('sentiment') == 'positive' else -1 if news.get('sentiment') == 'negative' else 0
        contributions['news_sentiment'] = {
            'score': news_confidence * news_sentiment / 100,  # -1 to 1
            'weight': self.feature_weights['news_sentiment'],
            'weighted_contribution': (news_confidence * news_sentiment / 100) * self.feature_weights['news_sentiment'],
            'details': f"Sentiment: {news.get('sentiment', 'neutral')}, Confidence: {news_confidence}%"
        }

        # Stats probability contribution
        stats = agent_reports.get('stats', {})
        stats_prob = stats.get('estimated_probability', 0.5)
        stats_confidence = stats.get('confidence', 50)
        # Convert probability to score (-1 to 1): prob=0.7 → score=0.4, prob=0.3 → score=-0.4
        stats_score = (stats_prob - 0.5) * 2
        contributions['stats_probability'] = {
            'score': stats_score,
            'weight': self.feature_weights['stats_probability'],
            'weighted_contribution': stats_score * self.feature_weights['stats_probability'],
            'details': f"Estimated probability: {stats_prob:.3f}, Confidence: {stats_confidence}%"
        }

        # Memory lessons contribution
        memory = agent_reports.get('memory', {})
        memory_recommendation = memory.get('recommendation', 'SKIP')
        memory_confidence = memory.get('confidence', 50)
        memory_score = 1 if memory_recommendation == 'YES' else -1 if memory_recommendation == 'NO' else 0
        contributions['memory_lessons'] = {
            'score': memory_score * (memory_confidence / 100),
            'weight': self.feature_weights['memory_lessons'],
            'weighted_contribution': memory_score * (memory_confidence / 100) * self.feature_weights['memory_lessons'],
            'details': f"Recommendation: {memory_recommendation}, Confidence: {memory_confidence}%"
        }

        # Devil's advocate risk contribution (negative contribution)
        devils = agent_reports.get('devils', {})
        risk_score = devils.get('risk_score', 50)
        devils_score = -(risk_score - 50) / 50  # High risk = negative contribution
        contributions['devils_advocate_risk'] = {
            'score': devils_score,
            'weight': self.feature_weights['devils_advocate_risk'],
            'weighted_contribution': devils_score * self.feature_weights['devils_advocate_risk'],
            'details': f"Risk score: {risk_score}/100, Verdict: {devils.get('verdict', 'N/A')}"
        }

        # Kelly edge contribution
        kelly = decision_data.get('kelly_analysis', {})
        kelly_edge = kelly.get('edge', 0)
        kelly_has_edge = kelly.get('has_edge', False)
        kelly_score = kelly_edge if kelly_has_edge else 0
        contributions['kelly_edge'] = {
            'score': kelly_score,
            'weight': self.feature_weights['kelly_edge'],
            'weighted_contribution': kelly_score * self.feature_weights['kelly_edge'],
            'details': f"Edge: {kelly_edge*100:+.2f}%, Has edge: {kelly_has_edge}"
        }

        # Smart money signal contribution (if available)
        smart_money = decision_data.get('smart_money', {})
        if smart_money:
            sentiment_score = smart_money.get('aggregate_sentiment', {}).get('score', 0)
            contributions['smart_money_signal'] = {
                'score': sentiment_score,
                'weight': self.feature_weights['smart_money_signal'],
                'weighted_contribution': sentiment_score * self.feature_weights['smart_money_signal'],
                'details': f"Sentiment: {smart_money.get('aggregate_sentiment', {}).get('label', 'neutral')}, Score: {sentiment_score:.2f}"
            }
        else:
            contributions['smart_money_signal'] = {
                'score': 0,
                'weight': 0,
                'weighted_contribution': 0,
                'details': "No smart money data available"
            }

        return contributions

    def _generate_explanation_text(self, decision: str, confidence: int, contributions: Dict) -> str:
        """Generate human-readable explanation."""

        # Sort contributions by weighted impact
        sorted_contributions = sorted(
            contributions.items(),
            key=lambda x: abs(x[1]['weighted_contribution']),
            reverse=True
        )

        explanation = f"**Decision: {decision}** (Confidence: {confidence}%)\n\n"
        explanation += "**Why this decision?**\n\n"

        # Top 3 contributing factors
        for i, (feature, data) in enumerate(sorted_contributions[:3], 1):
            impact = data['weighted_contribution']
            if abs(impact) < 0.01:
                continue

            direction = "supported" if impact > 0 else "opposed"
            feature_name = feature.replace('_', ' ').title()

            explanation += f"{i}. **{feature_name}** {direction} this decision:\n"
            explanation += f"   - {data['details']}\n"
            explanation += f"   - Impact: {abs(impact)*100:.1f}% (weight: {data['weight']*100:.0f}%)\n\n"

        # Summary
        total_positive = sum(c['weighted_contribution'] for c in contributions.values() if c['weighted_contribution'] > 0)
        total_negative = sum(c['weighted_contribution'] for c in contributions.values() if c['weighted_contribution'] < 0)

        explanation += f"**Net Score**: {total_positive + total_negative:.2f} "
        explanation += f"(+{total_positive:.2f} bullish, {total_negative:.2f} bearish)\n"

        return explanation

    def _identify_key_factors(self, contributions: Dict) -> List[str]:
        """Identify top 3 key deciding factors."""

        sorted_contributions = sorted(
            contributions.items(),
            key=lambda x: abs(x[1]['weighted_contribution']),
            reverse=True
        )

        key_factors = []
        for feature, data in sorted_contributions[:3]:
            if abs(data['weighted_contribution']) > 0.01:
                key_factors.append(f"{feature.replace('_', ' ').title()}: {data['details']}")

        return key_factors

    def _generate_decision_pathway(self, decision_data: Dict, contributions: Dict) -> List[str]:
        """Generate decision pathway (step-by-step how we arrived at decision)."""

        pathway = [
            "1. Analyzed market fundamentals via Stats Agent",
            "2. Checked news sentiment and market buzz",
            "3. Reviewed historical lessons and patterns from Memory Agent",
            "4. Devil's Advocate challenged the consensus for risks",
            "5. Kelly Criterion calculated mathematical edge",
        ]

        # Add smart money if available
        if decision_data.get('smart_money'):
            pathway.append("6. Checked smart money signals from Twitter/Reddit")

        # Add final synthesis
        pathway.append(f"7. Orchestrator synthesized all inputs → Final decision: {decision_data['decision']}")

        return pathway

    def _assess_risks(self, decision_data: Dict) -> Dict:
        """Assess key risks for this decision."""

        devils = decision_data.get('agent_reports', {}).get('devils', {})
        kelly = decision_data.get('kelly_analysis', {})

        risks = {
            'identified_risks': devils.get('risks', []),
            'risk_score': devils.get('risk_score', 50),
            'edge_risk': "Low edge" if abs(kelly.get('edge', 0)) < 0.05 else "Acceptable edge",
            'correlation_risk': decision_data.get('correlation_check', {}).get('reason', 'Not checked'),
            'overall_risk_level': self._calculate_overall_risk(decision_data)
        }

        return risks

    def _calculate_overall_risk(self, decision_data: Dict) -> str:
        """Calculate overall risk level: LOW/MEDIUM/HIGH."""

        risk_factors = 0

        # Check confidence
        if decision_data.get('confidence_score', 0) < 70:
            risk_factors += 1

        # Check Kelly edge
        if not decision_data.get('kelly_analysis', {}).get('has_edge', False):
            risk_factors += 1

        # Check devil's advocate
        if decision_data.get('agent_reports', {}).get('devils', {}).get('risk_score', 0) > 70:
            risk_factors += 1

        # Determine level
        if risk_factors == 0:
            return "LOW"
        elif risk_factors == 1:
            return "MEDIUM"
        else:
            return "HIGH"


# ============================================
# HELPER: Print Explanation
# ============================================

def print_explanation(explanation: Dict):
    """Pretty print explanation."""

    print("\n" + "="*70)
    print("🔍 DECISION EXPLANATION")
    print("="*70)
    print(explanation['explanation_text'])
    print("\n" + "-"*70)
    print("📋 KEY FACTORS:")
    for i, factor in enumerate(explanation['key_factors'], 1):
        print(f"   {i}. {factor}")

    print("\n" + "-"*70)
    print("🛤️ DECISION PATHWAY:")
    for step in explanation['decision_pathway']:
        print(f"   {step}")

    print("\n" + "-"*70)
    print("⚠️ RISK ASSESSMENT:")
    print(f"   Overall Risk Level: {explanation['risk_assessment']['overall_risk_level']}")
    print(f"   Risk Score: {explanation['risk_assessment']['risk_score']}/100")
    if explanation['risk_assessment']['identified_risks']:
        print(f"   Identified Risks:")
        for risk in explanation['risk_assessment']['identified_risks'][:3]:
            print(f"      - {risk}")

    print("="*70 + "\n")


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧪 Testing Explainability Engine...\n")

    engine = ExplainabilityEngine()

    # Mock decision data
    mock_decision = {
        'decision': 'YES',
        'confidence_score': 78,
        'agent_reports': {
            'news': {
                'sentiment': 'positive',
                'confidence': 75
            },
            'stats': {
                'estimated_probability': 0.68,
                'confidence': 72
            },
            'memory': {
                'recommendation': 'YES',
                'confidence': 80
            },
            'devils': {
                'risk_score': 42,
                'verdict': 'PROCEED_WITH_CAUTION',
                'risks': ['Regulatory uncertainty', 'Market volatility']
            }
        },
        'kelly_analysis': {
            'edge': 0.13,
            'has_edge': True,
            'kelly_bet_percent': 10.0
        },
        'smart_money': {
            'aggregate_sentiment': {
                'score': 0.6,
                'label': 'bullish'
            }
        }
    }

    # Generate explanation
    explanation = engine.explain_decision(mock_decision)

    # Print
    print_explanation(explanation)

    print("✅ Explainability Engine tests complete!")
