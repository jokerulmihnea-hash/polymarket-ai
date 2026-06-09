"""
Multi-Agent Debate System cu NVIDIA API

3 agenți NVIDIA dezbat între ei înainte de decizia finală:
- Agent PRO (bullish, caută argumente pentru YES)
- Agent CONTRA (bearish, caută argumente pentru NO)
- Agent NEUTRAL (moderator, analiză obiectivă)

Orchestrator sintetizează după 3 runde de debate.
"""

from nvidia_api import NvidiaAPI
from typing import Dict, List
import json


class DebateSystem:
    """
    Multi-agent debate pentru decision making superior.
    """

    def __init__(self):
        self.nvidia = NvidiaAPI()
        self.debate_rounds = 3
        self.enabled = self.nvidia.api_key is not None

    def run_debate(self, market: Dict, context: str = "") -> Dict:
        """
        Rulează debate complet între agenți.

        Args:
            market: Market data
            context: Additional context (news, smart money, etc.)

        Returns:
            Final decision după debate
        """
        # Check if NVIDIA API is available
        if not self.enabled:
            print(f"\n⚠️ DEBATE SYSTEM SKIPPED (NVIDIA API not configured)")
            return {
                'decision': 'SKIP',
                'confidence_score': 0,
                'reasoning': 'Debate system requires NVIDIA API',
                'debate_winner': 'N/A'
            }

        print(f"\n🎭 MULTI-AGENT DEBATE SYSTEM")
        print(f"=" * 70)
        print(f"Market: {market['question'][:60]}")
        print(f"=" * 70)

        # Initialize debate state
        debate_history = []

        # Round 1: Initial positions
        print(f"\n📢 ROUND 1: Initial Positions")
        print("-" * 70)

        pro_agent = self._agent_pro_initial(market, context)
        print(f"✅ PRO Agent: {pro_agent['position'][:100]}...")

        contra_agent = self._agent_contra_initial(market, context)
        print(f"❌ CONTRA Agent: {contra_agent['position'][:100]}...")

        neutral_agent = self._agent_neutral_initial(market, context)
        print(f"⚖️ NEUTRAL Agent: {neutral_agent['position'][:100]}...")

        debate_history.append({
            'round': 1,
            'pro': pro_agent,
            'contra': contra_agent,
            'neutral': neutral_agent
        })

        # Round 2: Rebuttals
        print(f"\n📢 ROUND 2: Rebuttals")
        print("-" * 70)

        pro_rebuttal = self._agent_pro_rebuttal(market, contra_agent['position'])
        print(f"✅ PRO Rebuttal: {pro_rebuttal[:100]}...")

        contra_rebuttal = self._agent_contra_rebuttal(market, pro_agent['position'])
        print(f"❌ CONTRA Rebuttal: {contra_rebuttal[:100]}...")

        debate_history.append({
            'round': 2,
            'pro_rebuttal': pro_rebuttal,
            'contra_rebuttal': contra_rebuttal
        })

        # Round 3: Final arguments
        print(f"\n📢 ROUND 3: Final Arguments")
        print("-" * 70)

        pro_final = self._agent_pro_final(market, debate_history)
        print(f"✅ PRO Final: {pro_final[:100]}...")

        contra_final = self._agent_contra_final(market, debate_history)
        print(f"❌ CONTRA Final: {contra_final[:100]}...")

        debate_history.append({
            'round': 3,
            'pro_final': pro_final,
            'contra_final': contra_final
        })

        # Orchestrator synthesis
        print(f"\n🎯 ORCHESTRATOR SYNTHESIS")
        print("-" * 70)

        final_decision = self._orchestrator_synthesis(market, debate_history)

        print(f"\n✅ Final Decision: {final_decision['decision']}")
        print(f"   Confidence: {final_decision['confidence_score']}%")
        print(f"   Winner: {final_decision.get('debate_winner', 'N/A')}")

        return final_decision

    def _agent_pro_initial(self, market: Dict, context: str) -> Dict:
        """Agent PRO - bullish initial position."""
        prompt = f"""You are the PRO agent in a debate about this prediction market.
Your role: Find strong arguments for YES/bullish outcome.

Market: {market['question']}
Current Price: {market.get('yes_price', 0.5)}
{f"Context: {context}" if context else ""}

Provide 3-5 strong arguments for YES in 2-3 sentences total. Be persuasive."""

        messages = [
            {"role": "system", "content": "You are a bullish analyst. Find strong arguments for YES."},
            {"role": "user", "content": prompt}
        ]

        response = self.nvidia.chat(messages, model='llama', temperature=0.7)

        # Check for errors
        if response.startswith('ERROR'):
            print(f"   ⚠️ PRO Agent error: {response[:100]}")
            return {
                'agent': 'PRO',
                'stance': 'YES',
                'position': 'ERROR: NVIDIA API unavailable',
                'model': 'llama'
            }

        return {
            'agent': 'PRO',
            'stance': 'YES',
            'position': response,
            'model': 'llama'
        }

    def _agent_contra_initial(self, market: Dict, context: str) -> Dict:
        """Agent CONTRA - bearish initial position."""
        prompt = f"""You are the CONTRA agent in a debate about this prediction market.
Your role: Find strong arguments for NO/bearish outcome.

Market: {market['question']}
Current Price: {market.get('yes_price', 0.5)}
{f"Context: {context}" if context else ""}

Provide 3-5 strong arguments for NO in 2-3 sentences total. Be persuasive."""

        messages = [
            {"role": "system", "content": "You are a bearish analyst. Find strong arguments for NO."},
            {"role": "user", "content": prompt}
        ]

        response = self.nvidia.chat(messages, model='mistral', temperature=0.7)

        # Check for errors
        if response.startswith('ERROR'):
            print(f"   ⚠️ CONTRA Agent error: {response[:100]}")
            return {
                'agent': 'CONTRA',
                'stance': 'NO',
                'position': 'ERROR: NVIDIA API unavailable',
                'model': 'mistral'
            }

        return {
            'agent': 'CONTRA',
            'stance': 'NO',
            'position': response,
            'model': 'mistral'
        }

    def _agent_neutral_initial(self, market: Dict, context: str) -> Dict:
        """Agent NEUTRAL - objective analysis."""
        prompt = f"""You are the NEUTRAL moderator in a debate about this prediction market.
Your role: Objective analysis, weighing both sides.

Market: {market['question']}
Current Price: {market.get('yes_price', 0.5)}
{f"Context: {context}" if context else ""}

Provide objective analysis of key factors affecting this market. 2-3 sentences."""

        messages = [
            {"role": "system", "content": "You are an objective analyst. Analyze both sides fairly."},
            {"role": "user", "content": prompt}
        ]

        response = self.nvidia.chat(messages, model='mixtral', temperature=0.5)

        return {
            'agent': 'NEUTRAL',
            'stance': 'OBJECTIVE',
            'position': response,
            'model': 'mixtral'
        }

    def _agent_pro_rebuttal(self, market: Dict, contra_position: str) -> str:
        """Agent PRO responds to CONTRA."""
        prompt = f"""You are the PRO agent. The CONTRA agent argued:

"{contra_position}"

Rebut their arguments in 1-2 sentences. Be concise and strong."""

        messages = [
            {"role": "system", "content": "Rebut the bearish arguments effectively."},
            {"role": "user", "content": prompt}
        ]

        return self.nvidia.chat(messages, model='llama', temperature=0.7)

    def _agent_contra_rebuttal(self, market: Dict, pro_position: str) -> str:
        """Agent CONTRA responds to PRO."""
        prompt = f"""You are the CONTRA agent. The PRO agent argued:

"{pro_position}"

Rebut their arguments in 1-2 sentences. Be concise and strong."""

        messages = [
            {"role": "system", "content": "Rebut the bullish arguments effectively."},
            {"role": "user", "content": prompt}
        ]

        return self.nvidia.chat(messages, model='mistral', temperature=0.7)

    def _agent_pro_final(self, market: Dict, debate_history: List[Dict]) -> str:
        """Agent PRO final argument."""
        prompt = f"""Make your final argument for YES in 1 sentence. Strongest point only."""

        messages = [
            {"role": "system", "content": "Final bullish argument."},
            {"role": "user", "content": prompt}
        ]

        return self.nvidia.chat(messages, model='llama', temperature=0.6)

    def _agent_contra_final(self, market: Dict, debate_history: List[Dict]) -> str:
        """Agent CONTRA final argument."""
        prompt = f"""Make your final argument for NO in 1 sentence. Strongest point only."""

        messages = [
            {"role": "system", "content": "Final bearish argument."},
            {"role": "user", "content": prompt}
        ]

        return self.nvidia.chat(messages, model='mistral', temperature=0.6)

    def _orchestrator_synthesis(self, market: Dict, debate_history: List[Dict]) -> Dict:
        """Orchestrator sintetizează debate-ul."""

        # Build debate summary
        debate_summary = f"""DEBATE SUMMARY:

Round 1:
- PRO: {debate_history[0]['pro']['position'][:200]}
- CONTRA: {debate_history[0]['contra']['position'][:200]}
- NEUTRAL: {debate_history[0]['neutral']['position'][:200]}

Round 2:
- PRO Rebuttal: {debate_history[1]['pro_rebuttal'][:150]}
- CONTRA Rebuttal: {debate_history[1]['contra_rebuttal'][:150]}

Round 3:
- PRO Final: {debate_history[2]['pro_final'][:100]}
- CONTRA Final: {debate_history[2]['contra_final'][:100]}
"""

        prompt = f"""You are the final orchestrator. You watched a debate between PRO and CONTRA agents.

Market: {market['question']}
Current Price: {market.get('yes_price', 0.5)}

{debate_summary}

Based on the debate, who won and what should we do?

Respond in JSON:
{{
    "decision": "YES/NO/SKIP",
    "confidence_score": 0-100,
    "estimated_probability": 0.0-1.0,
    "debate_winner": "PRO/CONTRA/TIE",
    "reasoning": "why this decision based on debate",
    "key_winning_argument": "strongest argument that won"
}}

Output ONLY JSON."""

        messages = [
            {"role": "system", "content": "You are the final judge. Decide based on debate quality."},
            {"role": "user", "content": prompt}
        ]

        response = self.nvidia.chat(messages, model='llama', temperature=0.3)

        # Parse JSON
        try:
            if '```json' in response:
                response = response.split('```json')[1].split('```')[0].strip()
            elif '```' in response:
                response = response.split('```')[1].split('```')[0].strip()

            result = json.loads(response)
            result['debate_history'] = debate_history
            result['provider'] = 'nvidia_debate'
            return result

        except Exception as e:
            print(f"⚠️ Parse error: {e}")
            return {
                'decision': 'SKIP',
                'confidence_score': 0,
                'estimated_probability': 0.5,
                'reasoning': f"Parse error: {e}",
                'debate_winner': 'ERROR',
                'provider': 'nvidia_debate'
            }


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧪 Testing Multi-Agent Debate System...\n")

    debate = DebateSystem()

    # Test market
    mock_market = {
        'question': 'Will Bitcoin reach $100,000 by end of 2026?',
        'yes_price': 0.55,
        'volume_24h': 500000
    }

    # Optional context
    context = "Recent news: Bitcoin ETF approvals, institutional adoption increasing, but macro environment uncertain."

    # Run debate
    result = debate.run_debate(mock_market, context)

    print("\n" + "="*70)
    print("📊 DEBATE RESULT")
    print("="*70)
    print(json.dumps(result, indent=2, default=str))

    print("\n✅ Debate System tests complete!")
