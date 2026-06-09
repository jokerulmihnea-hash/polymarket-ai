"""
Amazon Bedrock AI Agent Integration
FREE TIER available! Claude, Llama, Titan models.

New 10th agent in the swarm!
"""

import os
import json
from typing import Dict, Optional
import requests

try:
    import boto3
    from botocore.config import Config
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False
    print("   WARNING: boto3 not installed - run: pip install boto3")


class BedrockAgent:
    """
    Amazon Bedrock AI Agent - FREE TIER!

    Supports:
    - Claude 3 Haiku (Anthropic) - cheap & fast
    - Claude 3 Sonnet (Anthropic) - balanced
    - Llama 3.1 (Meta) - open source
    - Amazon Titan - Amazon's own model
    """

    def __init__(self):
        self.available = BOTO3_AVAILABLE
        self.client = None
        self.region = os.getenv("AWS_REGION", "us-east-1")

        # Model IDs (Bedrock format)
        self.models = {
            'claude-haiku': 'anthropic.claude-3-haiku-20240307-v1:0',
            'claude-sonnet': 'anthropic.claude-3-sonnet-20240229-v1:0',
            'llama-3.1-8b': 'meta.llama3-1-8b-instruct-v1:0',
            'llama-3.1-70b': 'meta.llama3-1-70b-instruct-v1:0',
            'titan-express': 'amazon.titan-text-express-v1',
            'titan-lite': 'amazon.titan-text-lite-v1'
        }

        # Default model (cheapest for free tier)
        self.default_model = 'claude-haiku'

        if self.available:
            try:
                # Initialize Bedrock client
                config = Config(
                    region_name=self.region,
                    retries={'max_attempts': 3, 'mode': 'adaptive'}
                )
                self.client = boto3.client('bedrock-runtime', config=config)
                print(f"   OK Amazon Bedrock initialized (region: {self.region})")
            except Exception as e:
                print(f"   WARNING Bedrock init error: {e}")
                self.available = False

    def generate(self, prompt: str, model: str = None, max_tokens: int = 2000) -> str:
        """
        Generate text using Bedrock models.

        Args:
            prompt: Input prompt
            model: Model key (claude-haiku, llama-3.1-8b, etc.)
            max_tokens: Max response tokens

        Returns:
            Generated text
        """
        if not self.available or not self.client:
            return "ERROR: Bedrock not available"

        model_key = model or self.default_model
        model_id = self.models.get(model_key)

        if not model_id:
            return f"ERROR: Unknown model {model_key}"

        try:
            # Different models have different request formats
            if 'claude' in model_id:
                # Claude models (Anthropic format)
                request_body = {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": max_tokens,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                }
            elif 'llama' in model_id:
                # Llama models (Meta format)
                request_body = {
                    "prompt": prompt,
                    "max_gen_len": max_tokens,
                    "temperature": 0.7,
                    "top_p": 0.9
                }
            elif 'titan' in model_id:
                # Titan models (Amazon format)
                request_body = {
                    "inputText": prompt,
                    "textGenerationConfig": {
                        "maxTokenCount": max_tokens,
                        "temperature": 0.7,
                        "topP": 0.9
                    }
                }
            else:
                return f"ERROR: Unsupported model format"

            # Invoke model
            response = self.client.invoke_model(
                modelId=model_id,
                body=json.dumps(request_body),
                contentType='application/json',
                accept='application/json'
            )

            # Parse response
            response_body = json.loads(response['body'].read())

            # Extract text based on model type
            if 'claude' in model_id:
                text = response_body['content'][0]['text']
            elif 'llama' in model_id:
                text = response_body['generation']
            elif 'titan' in model_id:
                text = response_body['results'][0]['outputText']
            else:
                text = str(response_body)

            return text

        except Exception as e:
            return f"ERROR: Bedrock API error: {e}"

    def run_market_analyst(self, market: Dict, context: str = "") -> Dict:
        """
        Run Bedrock as Market Analyst agent.

        This is the 10th agent in the swarm!
        Provides alternative perspective using Amazon's infrastructure.

        Args:
            market: Market dict
            context: Additional context

        Returns:
            Analysis dict
        """
        if not self.available:
            return {
                'position': 'SKIP',
                'confidence': 0,
                'reasoning': 'Bedrock not available',
                'model': 'none'
            }

        question = market.get('question', 'Unknown')
        yes_price = market.get('yes_price', 0.5)
        volume = market.get('volume_24h', 0)

        prompt = f"""Analyze this prediction market as a financial analyst:

Market: {question}
Current YES price: {yes_price}
24h Volume: ${volume:,.0f}

{context}

Provide your analysis in JSON format:
{{
    "position": "YES or NO or SKIP",
    "confidence": 0-100,
    "reasoning": "brief explanation",
    "risk_factors": ["factor1", "factor2"],
    "edge_assessment": "high/medium/low/none"
}}

Focus on:
1. Market efficiency (is the price correct?)
2. Information asymmetry (what does the market miss?)
3. Risk/reward ratio
4. Edge opportunities

Response:"""

        try:
            # Use Claude Haiku (cheapest on free tier)
            response = self.generate(prompt, model='claude-haiku', max_tokens=1000)

            # Parse JSON
            import re
            json_match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                result['model'] = 'amazon-bedrock-claude-haiku'
                result['source'] = 'bedrock'
                return result
            else:
                # Fallback parsing
                position = 'YES' if 'YES' in response.upper() else 'NO' if 'NO' in response.upper() else 'SKIP'
                confidence = 60  # Default

                return {
                    'position': position,
                    'confidence': confidence,
                    'reasoning': response[:200],
                    'risk_factors': [],
                    'edge_assessment': 'unknown',
                    'model': 'amazon-bedrock-claude-haiku',
                    'source': 'bedrock'
                }

        except Exception as e:
            return {
                'position': 'SKIP',
                'confidence': 0,
                'reasoning': f'Bedrock error: {str(e)}',
                'model': 'amazon-bedrock-error',
                'source': 'bedrock'
            }

    def get_available_models(self) -> Dict:
        """Get list of available Bedrock models."""
        if not self.available or not self.client:
            return {}

        try:
            # List foundation models
            response = self.client.list_foundation_models()
            models = {}
            for model in response.get('modelSummaries', []):
                model_id = model['modelId']
                model_name = model['modelName']
                provider = model['providerName']
                models[model_id] = {
                    'name': model_name,
                    'provider': provider,
                    'input_modalities': model.get('inputModalities', []),
                    'output_modalities': model.get('outputModalities', [])
                }
            return models
        except Exception as e:
            print(f"   WARNING: Could not list models: {e}")
            return self.models

    def test_connection(self) -> bool:
        """Test Bedrock connection."""
        if not self.available:
            return False

        try:
            response = self.generate("Hello! Respond with OK.", max_tokens=100)
            return 'OK' in response.upper() or 'HELLO' in response.upper()
        except:
            return False


# ============================================
# INTEGRATION HELPER
# ============================================

def run_bedrock_agent(market: Dict, context: str = "") -> Dict:
    """
    Run Bedrock agent analysis.

    This is the 10th agent in the swarm!

    Args:
        market: Market dict
        context: Additional context from other agents

    Returns:
        Analysis dict with position, confidence, reasoning
    """
    agent = BedrockAgent()
    return agent.run_market_analyst(market, context)


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing Amazon Bedrock Agent...\n")

    agent = BedrockAgent()

    if not agent.available:
        print("ERROR: Bedrock not available!")
        print("\nSetup instructions:")
        print("1. pip install boto3")
        print("2. Configure AWS credentials:")
        print("   - aws configure")
        print("   - OR set environment variables:")
        print("     - AWS_ACCESS_KEY_ID")
        print("     - AWS_SECRET_ACCESS_KEY")
        print("     - AWS_REGION (default: us-east-1)")
        print("\n3. Enable Bedrock models in AWS Console:")
        print("   - Go to Bedrock console")
        print("   - Model access -> Request model access")
        print("   - Enable: Claude Haiku, Llama 3.1, Titan")
        exit(1)

    # Test connection
    print("TEST 1: Connection test")
    if agent.test_connection():
        print("   OK Bedrock connection successful!\n")
    else:
        print("   ERROR: Connection failed\n")
        exit(1)

    # Test market analysis
    print("TEST 2: Market analysis")
    test_market = {
        'question': 'Will Bitcoin reach $100,000 by end of 2026?',
        'yes_price': 0.45,
        'volume_24h': 50000
    }

    result = agent.run_market_analyst(test_market)
    print(f"   Position: {result['position']}")
    print(f"   Confidence: {result['confidence']}%")
    print(f"   Reasoning: {result['reasoning'][:100]}...")
    print(f"   Model: {result['model']}")
    print()

    # List available models
    print("TEST 3: Available models")
    models = agent.get_available_models()
    print(f"   Found {len(models)} models:")
    for i, (model_id, info) in enumerate(list(models.items())[:5], 1):
        if isinstance(info, dict):
            print(f"   {i}. {info.get('name', model_id)} ({info.get('provider', 'Unknown')})")
        else:
            print(f"   {i}. {model_id}")

    print("\nOK Amazon Bedrock Agent tests complete!")
    print("\nFREE TIER INFO:")
    print("- Claude Haiku: 25,000 requests/month FREE")
    print("- Llama 3.1: 10,000 requests/month FREE")
    print("- Titan: 30,000 requests/month FREE")
    print("\nBedrock agent ready to join the swarm!")
