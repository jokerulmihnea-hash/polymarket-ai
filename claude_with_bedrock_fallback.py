"""
Claude API with Bedrock Fallback
Daca Claude ramane fara credite, switch automat la Amazon Bedrock!
"""

import os
from anthropic import Anthropic
from bedrock_agent import BedrockAgent

# Initialize both clients
anthropic_client = None
bedrock_fallback = None

try:
    anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    print("   OK Claude API initialized")
except Exception as e:
    print(f"   WARNING Claude API unavailable: {e}")

try:
    bedrock_fallback = BedrockAgent()
    if bedrock_fallback.available:
        print(f"   OK Bedrock fallback ready (region: {bedrock_fallback.region})")
    else:
        print("   WARNING Bedrock fallback not available (AWS credentials missing)")
        bedrock_fallback = None
except Exception as e:
    print(f"   WARNING Bedrock fallback init error: {e}")
    bedrock_fallback = None


class ClaudeWithBedrockFallback:
    """
    Claude API wrapper cu Bedrock fallback automat.

    Daca Claude:
    - Rate limit (429)
    - Out of credits (402)
    - Server error (500+)

    -> Switch automat la Amazon Bedrock Claude Haiku (FREE TIER!)
    """

    def __init__(self):
        self.claude_available = anthropic_client is not None
        self.bedrock_available = bedrock_fallback is not None and bedrock_fallback.available
        self.use_fallback = False
        self.fallback_reason = None

    def generate(self, prompt: str, model: str = "claude-haiku", max_tokens: int = 4000) -> str:
        """
        Generate with Claude, fallback to Bedrock if needed.

        Args:
            prompt: User prompt
            model: Model name (claude-haiku, claude-sonnet, etc.)
            max_tokens: Max response tokens

        Returns:
            Generated text
        """
        # Try Claude first (if available and not in fallback mode)
        if self.claude_available and not self.use_fallback:
            try:
                # Map model names
                model_map = {
                    'claude-haiku': 'claude-3-haiku-20240307',
                    'claude-sonnet': 'claude-3-sonnet-20240229',
                    'claude-opus': 'claude-3-opus-20240229'
                }
                anthropic_model = model_map.get(model, 'claude-3-haiku-20240307')

                response = anthropic_client.messages.create(
                    model=anthropic_model,
                    max_tokens=max_tokens,
                    messages=[{"role": "user", "content": prompt}]
                )

                return response.content[0].text

            except Exception as e:
                error_str = str(e)

                # Check if error triggers fallback
                if any(code in error_str for code in ['429', '402', '500', '503', 'rate_limit', 'insufficient_quota', 'overloaded']):
                    print(f"   WARNING Claude error ({error_str[:50]}...) -> SWITCHING TO BEDROCK FALLBACK!")
                    self.use_fallback = True
                    self.fallback_reason = error_str[:100]

                    # Retry with Bedrock
                    if self.bedrock_available:
                        return self._generate_with_bedrock(prompt, model, max_tokens)
                    else:
                        return f"ERROR: Claude failed and Bedrock fallback not available: {error_str}"
                else:
                    # Non-fallback error (e.g., invalid request)
                    return f"ERROR: Claude API error: {error_str}"

        # Use Bedrock fallback
        elif self.bedrock_available:
            if not self.use_fallback:
                print("   INFO Using Bedrock (Claude not available)")
            return self._generate_with_bedrock(prompt, model, max_tokens)
        else:
            return "ERROR: Neither Claude nor Bedrock available"

    def _generate_with_bedrock(self, prompt: str, model: str, max_tokens: int) -> str:
        """Generate using Bedrock."""
        try:
            # Use Claude Haiku on Bedrock (same model, different infrastructure)
            bedrock_model = 'claude-haiku' if 'haiku' in model else 'claude-sonnet'
            return bedrock_fallback.generate(prompt, model=bedrock_model, max_tokens=max_tokens)
        except Exception as e:
            return f"ERROR: Bedrock fallback failed: {e}"

    def is_using_fallback(self) -> bool:
        """Check if currently using Bedrock fallback."""
        return self.use_fallback

    def get_status(self) -> dict:
        """Get current status."""
        return {
            'claude_available': self.claude_available,
            'bedrock_available': self.bedrock_available,
            'using_fallback': self.use_fallback,
            'fallback_reason': self.fallback_reason
        }

    def reset_fallback(self):
        """Reset fallback mode (try Claude again)."""
        self.use_fallback = False
        self.fallback_reason = None
        print("   INFO Fallback mode reset - will try Claude again")


# Singleton instance
_fallback_instance = None

def get_claude_with_fallback():
    """Get singleton instance."""
    global _fallback_instance
    if _fallback_instance is None:
        _fallback_instance = ClaudeWithBedrockFallback()
    return _fallback_instance


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing Claude with Bedrock Fallback...\n")

    client = ClaudeWithBedrockFallback()

    print("Status:")
    status = client.get_status()
    print(f"  Claude available: {status['claude_available']}")
    print(f"  Bedrock available: {status['bedrock_available']}")
    print(f"  Using fallback: {status['using_fallback']}")
    print()

    if not status['claude_available'] and not status['bedrock_available']:
        print("ERROR: Neither Claude nor Bedrock available!")
        print("\nSetup instructions:")
        print("1. Claude: Set ANTHROPIC_API_KEY in .env")
        print("2. Bedrock: Configure AWS credentials (aws configure)")
        exit(1)

    # Test generation
    print("Testing generation...")
    test_prompt = "Analyze this market: Will Bitcoin reach $100k by 2026? Current price: 0.45. Respond in 50 words."

    response = client.generate(test_prompt, max_tokens=200)
    print(f"\nResponse: {response[:200]}...")
    print()

    # Check final status
    final_status = client.get_status()
    print("Final status:")
    print(f"  Using fallback: {final_status['using_fallback']}")
    if final_status['fallback_reason']:
        print(f"  Reason: {final_status['fallback_reason']}")

    print("\nOK Claude with Bedrock Fallback tests complete!")
