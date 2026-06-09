"""
NVIDIA API Integration

Free access la modele premium via NVIDIA NGC:
- Llama 3.3 70B
- Mistral Large
- Mixtral 8x7B
- Yi 34B
- Nemotron

Usage cu OpenAI-compatible API.
"""

import os
from openai import OpenAI
from typing import Dict, List, Optional
import json


class NvidiaAPI:
    """
    Client pentru NVIDIA NGC API (OpenAI-compatible).
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
            api_key: NVIDIA API key (sau din env NVIDIA_API_KEY)
        """
        self.api_key = api_key or os.getenv("NVIDIA_API_KEY")

        if not self.api_key:
            print("⚠️ NVIDIA_API_KEY not found. Get free key at: https://build.nvidia.com/")

        # Client OpenAI-compatible pentru NVIDIA
        self.client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=self.api_key or "dummy"  # fallback pentru testing fără key
        )

        # Available models
        self.models = {
            'llama': 'meta/llama-3.3-70b-instruct',
            'mistral': 'mistralai/mistral-large-2-instruct',
            'mixtral': 'mistralai/mixtral-8x7b-instruct-v0.1',
            'yi': 'yi-large',
            'nemotron': 'nvidia/llama-3.1-nemotron-70b-instruct'
        }

    def chat(self, messages: List[Dict], model: str = 'llama', temperature: float = 0.7) -> str:
        """
        Chat completion via NVIDIA API.

        Args:
            messages: Lista de mesaje (format OpenAI)
            model: Model name (llama, mistral, mixtral, yi, nemotron)
            temperature: Temperature pentru sampling

        Returns:
            Response text
        """
        if not self.api_key:
            return "ERROR: NVIDIA_API_KEY not configured"

        try:
            model_id = self.models.get(model, self.models['llama'])

            response = self.client.chat.completions.create(
                model=model_id,
                messages=messages,
                temperature=temperature,
                max_tokens=2048
            )

            return response.choices[0].message.content

        except Exception as e:
            print(f"⚠️ NVIDIA API error: {e}")
            return f"ERROR: {e}"

    def analyze_market(self, market: Dict, context: str = "", model: str = 'llama') -> Dict:
        """
        Analizează o piață folosind NVIDIA model.

        Args:
            market: Market data
            context: Additional context (news, data, etc.)
            model: Model to use

        Returns:
            Analysis dict cu decision, confidence, reasoning
        """
        prompt = f"""You are an expert prediction market analyst using NVIDIA AI.

Market Question: {market.get('question', 'N/A')}
Current YES Price: {market.get('yes_price', 0.5)}
Volume 24h: ${market.get('volume_24h', 0):,.0f}

{f"Additional Context:\n{context}" if context else ""}

Analyze this market and provide your prediction in JSON format:
{{
    "decision": "YES/NO/SKIP",
    "confidence_score": 0-100,
    "estimated_probability": 0.0-1.0,
    "reasoning": "detailed explanation",
    "key_factors": ["factor1", "factor2", "factor3"]
}}

Output ONLY valid JSON, no other text."""

        messages = [
            {"role": "system", "content": "You are a prediction market expert. Always respond with valid JSON."},
            {"role": "user", "content": prompt}
        ]

        response = self.chat(messages, model=model, temperature=0.5)

        # Parse JSON
        try:
            # Extrage JSON din răspuns
            if '```json' in response:
                response = response.split('```json')[1].split('```')[0].strip()
            elif '```' in response:
                response = response.split('```')[1].split('```')[0].strip()

            result = json.loads(response)
            result['model'] = model
            result['provider'] = 'nvidia'
            return result

        except Exception as e:
            print(f"⚠️ Failed to parse NVIDIA response: {e}")
            return {
                'decision': 'SKIP',
                'confidence_score': 0,
                'estimated_probability': 0.5,
                'reasoning': f"Parse error: {e}",
                'model': model,
                'provider': 'nvidia'
            }

    def multi_model_consensus(self, market: Dict, context: str = "") -> Dict:
        """
        Obține consensus de la multiple modele NVIDIA.

        Args:
            market: Market data
            context: Additional context

        Returns:
            Aggregated analysis cu consensus vote
        """
        models_to_use = ['llama', 'mistral', 'mixtral']
        results = []

        print(f"🔄 Running multi-model consensus...")

        for model in models_to_use:
            print(f"   🤖 {model.upper()}...")
            result = self.analyze_market(market, context, model)
            results.append(result)

        # Calculate consensus
        decisions = [r['decision'] for r in results]
        yes_count = decisions.count('YES')
        no_count = decisions.count('NO')
        skip_count = decisions.count('SKIP')

        # Majority vote
        if yes_count > no_count and yes_count > skip_count:
            consensus = 'YES'
        elif no_count > yes_count and no_count > skip_count:
            consensus = 'NO'
        else:
            consensus = 'SKIP'

        # Average confidence
        avg_confidence = sum(r['confidence_score'] for r in results) / len(results)
        avg_probability = sum(r['estimated_probability'] for r in results) / len(results)

        # Combine reasoning
        combined_reasoning = "\n\n".join([
            f"**{r['model'].upper()}**: {r['reasoning'][:200]}"
            for r in results
        ])

        return {
            'decision': consensus,
            'confidence_score': int(avg_confidence),
            'estimated_probability': avg_probability,
            'reasoning': combined_reasoning,
            'consensus_breakdown': {
                'YES': yes_count,
                'NO': no_count,
                'SKIP': skip_count
            },
            'individual_results': results,
            'provider': 'nvidia_ensemble'
        }


# ============================================
# HELPER FUNCTIONS
# ============================================

def get_nvidia_client() -> NvidiaAPI:
    """Get singleton NVIDIA client."""
    return NvidiaAPI()


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧪 Testing NVIDIA API Integration...\n")

    # Check if API key exists
    api_key = os.getenv("NVIDIA_API_KEY")
    if not api_key:
        print("⚠️ WARNING: NVIDIA_API_KEY not found in environment")
        print("   Get free API key at: https://build.nvidia.com/")
        print("   Add to .env: NVIDIA_API_KEY=your_key_here")
        print("\n   Skipping live tests...\n")
    else:
        print(f"✅ NVIDIA_API_KEY found: {api_key[:20]}...\n")

        client = NvidiaAPI()

        # Test 1: Simple chat
        print("--- Test 1: Simple Chat ---")
        messages = [
            {"role": "user", "content": "What is 2+2? Answer in one word."}
        ]
        response = client.chat(messages, model='llama')
        print(f"Response: {response}\n")

        # Test 2: Market analysis
        print("--- Test 2: Market Analysis ---")
        mock_market = {
            'question': 'Will Bitcoin reach $100,000 by end of 2026?',
            'yes_price': 0.55,
            'volume_24h': 500000
        }

        result = client.analyze_market(mock_market, model='llama')
        print(f"Decision: {result['decision']}")
        print(f"Confidence: {result['confidence_score']}%")
        print(f"Probability: {result['estimated_probability']:.3f}")
        print(f"Reasoning: {result['reasoning'][:200]}...\n")

        # Test 3: Multi-model consensus
        print("--- Test 3: Multi-Model Consensus ---")
        consensus = client.multi_model_consensus(mock_market)
        print(f"Consensus: {consensus['decision']}")
        print(f"Avg Confidence: {consensus['confidence_score']}%")
        print(f"Breakdown: {consensus['consensus_breakdown']}")

    print("\n✅ NVIDIA API tests complete!")
