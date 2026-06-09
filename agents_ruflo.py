"""
Polymarket AI Agents cu orchestrator Ruflo V3
Coordoneaz  cei 5 agen i AI folosind swarm architecture.
"""

import os
import json
from datetime import datetime
from agents import (
    run_news_agent,
    run_stats_agent,
    run_memory_agent,
    run_devils_advocate,
    load_historical_data,
    parse_json,
    get_market_stats
)

# Import Quant Agent (6th agent)
try:
    from quant_agent import run_quant_agent
    QUANT_AGENT_AVAILABLE = True
except:
    QUANT_AGENT_AVAILABLE = False
    print("   WARNING: Quant Agent not available")

# Import Debate System (adversarial layer)
ENABLE_DEBATE = True  # Set False pentru a dezactiva debate layer
try:
    from debate_system import DebateSystem
    DEBATE_AVAILABLE = True
    debate_system = DebateSystem()
    print("   OK Debate System active (adversarial testing)")
except Exception as e:
    DEBATE_AVAILABLE = False
    ENABLE_DEBATE = False
    print(f"   WARNING: Debate System not available: {e}")

# Amazon Bedrock Agent (10th agent - FREE TIER!)
ENABLE_BEDROCK = True  # Set False to disable
try:
    from bedrock_agent import BedrockAgent
    bedrock_agent = BedrockAgent()
    BEDROCK_AVAILABLE = bedrock_agent.available
    if BEDROCK_AVAILABLE:
        print(f"   OK Amazon Bedrock Agent active (region: {bedrock_agent.region}) FREE TIER!")
    else:
        print("   WARNING: Bedrock configured but AWS credentials missing")
        print("           Run: aws configure OR set AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY")
except Exception as e:
    BEDROCK_AVAILABLE = False
    bedrock_agent = None
    ENABLE_BEDROCK = False
    print(f"   WARNING: Bedrock Agent unavailable: {e}")

# Import  client OpenAI pentru orchestrator
from openai import OpenAI
from dotenv import load_dotenv

# Import  Obsidian Brain pentru memoria persistent 
from obsidian_brain import get_brain

# Import  API Discovery pentru surse externe
import sys
sys.path.insert(0, '.claude-flow')
try:
    from api_discovery import get_api_discovery
    API_DISCOVERY_AVAILABLE = True
except:
    API_DISCOVERY_AVAILABLE = False

load_dotenv(override=True)

# Fix pentru variabile de environment problematice
if os.getenv("OPENAI_BASE_URL") and "\n" in os.getenv("OPENAI_BASE_URL"):
    os.environ["OPENAI_BASE_URL"] = "https://api.openai.com/v1"
if os.getenv("OPENAI_MODEL") == "@cf/moonshotai/kimi-k2.6":
    os.environ.pop("OPENAI_MODEL", None)

openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ============================================
# RUFLO SWARM ORCHESTRATOR
# ============================================

class RufloSwarmOrchestrator:
    """
    Orchestrator bazat pe Ruflo V3 pentru coordonarea agen ilor AI.
    Folose te adaptive coordination pentru optimizare dinamic .
    """

    def __init__(self):
        self.swarm_id = f"polymarket-swarm-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.agents = {
            "news": {"name": "News Agent", "model": "Groq Llama 3.3 70B", "priority": 1},
            "stats": {"name": "Stats Agent", "model": "GPT-4o mini", "priority": 2},
            "memory": {"name": "Memory Agent", "model": "Claude Haiku", "priority": 3},
            "quant": {"name": "Quant Agent", "model": "NVIDIA Llama 3.3 70B", "priority": 4},  # NEW!
            "devils": {"name": "Devil's Advocate", "model": "Groq Llama", "priority": 5},
            "orchestrator": {"name": "Final Orchestrator", "model": "GPT-4o mini", "priority": 6}
        }
        self.metrics = {
            "total_analyses": 0,
            "successful_analyses": 0,
            "failed_analyses": 0,
            "avg_confidence": 0.0,
            "decisions": {"YES": 0, "NO": 0, "SKIP": 0}
        }
        # Ini ializeaz  Obsidian Brain
        self.brain = get_brain()

    def initialize_swarm(self):
        """Ini ializeaz  swarm-ul adaptiv."""
        print(f"\nOK Ruflo Swarm Orchestrator v3.0")
        print(f"   Swarm ID: {self.swarm_id}")
        print(f"   Topology: Adaptive (Sequential Pipeline)")
        print(f"   Agents: {len(self.agents)}")

    def coordinate_analysis(self, market, historical_data=None):
        """
        Coordoneaz  analiza unei pie e folosind swarm architecture.

        Flow:
        1. News Agent   sentiment analysis
        2. Stats Agent   statistical analysis (cu date istorice)
        3. Memory Agent   historical patterns + Monte Carlo (cu date istorice)
        4. Devil's Advocate   contrarian challenge
        5. Final Orchestrator   synthesis + decision

        Args:
            market: dict cu informa ii despre pia 
            historical_data: dict cu date istorice din poly_data

        Returns:
            dict cu rezultatul complet al swarm-ului
        """
        self.metrics["total_analyses"] += 1

        print(f"\n  Swarm Analysis: {market['question'][:60]}...")
        print(f"   Specialitate: {market.get('specialty')} | YES: {market['yes_price']:.2f} | Vol: ${market['volume_24h']:,.0f}")
        print(f"\n   ---   Swarm Agents Deployed ---")

        try:
            #   Pre-analysis: Descoper  API-uri externe disponibile
            external_apis = []
            if API_DISCOVERY_AVAILABLE:
                try:
                    discovery = get_api_discovery()
                    enrichment = discovery.enrich_market_analysis(market)
                    external_apis = enrichment.get('apis_available', [])
                    if external_apis:
                        print(f"     {len(external_apis)} API-uri externe disponibile pentru  mbog ire")
                except Exception as e:
                    print(f"   WARNING API Discovery warning: {e}")

            # Agent 1: News Sentiment
            print(f"   OK Agent 1/5: News Agent (Priority: {self.agents['news']['priority']})")
            news_report = run_news_agent(market)

            # Agent 2: Statistical Analysis
            print(f"   OK Agent 2/5: Stats Agent (Priority: {self.agents['stats']['priority']})")
            stats_report = run_stats_agent(market, historical_data)

            # Agent 3: Memory + Monte Carlo
            print(f"   OK Agent 3/6: Memory Agent (Priority: {self.agents['memory']['priority']})")
            memory_report = run_memory_agent(market, historical_data)

            # Agent 4: NVIDIA Quant (Bayesian + Expected Value)
            quant_report = {}
            if QUANT_AGENT_AVAILABLE:
                print(f"   OK Agent 4/6: Quant Agent (Priority: {self.agents['quant']['priority']})")
                quant_report = run_quant_agent(market, news_report, stats_report)
            else:
                print(f"   WARNING Agent 4/6: Quant Agent SKIPPED (NVIDIA API unavailable)")

            # Agent 5: Amazon Bedrock Agent (NEW - 10th agent!)
            bedrock_report = None
            if ENABLE_BEDROCK and BEDROCK_AVAILABLE:
                print(f"   OK Agent 5/7: Amazon Bedrock (Market Analyst - FREE TIER)")
                try:
                    # Build context pentru Bedrock
                    bedrock_context = f"""
OTHER AGENTS ANALYSIS:
- News: {news_report.get('sentiment', 'neutral')} sentiment @ {news_report.get('confidence', 0)}% confidence
- Stats: {stats_report.get('estimated_probability', 0):.1%} probability (risk: {stats_report.get('risk_score', 'unknown')})
- Memory: {memory_report.get('recommendation', 'N/A')} recommendation
- Quant: Bayesian p={quant_report.get('bayesian_probability', 0):.3f}, EV={quant_report.get('expected_value_yes', 0):.2f}, Edge={quant_report.get('mathematical_edge', 0):+.1%}
"""
                    bedrock_report = bedrock_agent.run_market_analyst(market, bedrock_context)
                    print(f"   OK Bedrock: {bedrock_report.get('position')} @ {bedrock_report.get('confidence', 0)}% (edge: {bedrock_report.get('edge_assessment', 'unknown')})")
                except Exception as e:
                    print(f"   WARNING Bedrock error: {e}")
                    bedrock_report = {'position': 'SKIP', 'confidence': 0, 'reasoning': f'Error: {e}'}
            else:
                print(f"   SKIPPED Agent 5/7: Bedrock (not available)")
                bedrock_report = {'position': 'SKIP', 'confidence': 0, 'reasoning': 'Bedrock not configured'}

            # Agent 6: Devil's Advocate
            print(f"   OK Agent 6/7: Devil's Advocate (Priority: {self.agents['devils']['priority']})")
            devils_report = run_devils_advocate(market, news_report, stats_report, memory_report)

            # DEBATE DEBATE LAYER (adversarial testing  NAINTE de orchestrator)
            debate_result = None
            if ENABLE_DEBATE and DEBATE_AVAILABLE:
                print(f"\n   DEBATE DEBATE LAYER: Multi-Agent Adversarial Testing")
                print(f"   {'='*60}")
                try:
                    # Build context pentru debate din toate rapoartele
                    debate_context = f"""
NEWS: {news_report.get('sentiment', 'neutral')} @ {news_report.get('confidence', 0)}%
STATS: prob={stats_report.get('estimated_probability', 0):.3f} conf={stats_report.get('confidence', 0)}%
MEMORY: {memory_report.get('recommendation', 'N/A')} @ {memory_report.get('confidence', 0)}%
QUANT: bayesian_p={quant_report.get('bayesian_probability', 0):.3f} edge={quant_report.get('mathematical_edge', 0):+.3f}
DEVIL'S: risk={devils_report.get('risk_score', 0)}/100
"""
                    debate_result = debate_system.run_debate(market, debate_context)
                    print(f"   OK Debate complete: {debate_result.get('decision')} @ {debate_result.get('confidence_score', 0)}%")
                except Exception as e:
                    print(f"   WARNING Debate error (proceeding without): {e}")

            # Agent 7: Final Orchestrator (cu Ruflo synthesis + Bedrock + debate)
            print(f"\n   OK Agent 7/7: Ruflo Orchestrator (Priority: {self.agents['orchestrator']['priority']})")
            decision = self._ruflo_orchestrator_synthesis(
                market, news_report, stats_report, memory_report, quant_report, bedrock_report, devils_report, debate_result
            )

            # Update metrics
            self.metrics["successful_analyses"] += 1
            self.metrics["decisions"][decision.get("decision", "SKIP")] += 1

            # Calculate running average confidence
            confidence = decision.get("confidence_score", 0)
            total = self.metrics["total_analyses"]
            self.metrics["avg_confidence"] = (
                (self.metrics["avg_confidence"] * (total - 1) + confidence) / total
            )

            result = {
                'market': market,
                'swarm_id': self.swarm_id,
                'news_report': news_report,
                'stats_report': stats_report,
                'memory_report': memory_report,
                'quant_report': quant_report,
                'bedrock_report': bedrock_report,
                'devils_report': devils_report,
                'decision': decision,
                'swarm_metrics': self.get_metrics(),
                'external_apis': external_apis  # Public APIs disponibile
            }

            # BRAIN Scrie decizia  n Obsidian Brain
            try:
                decision_file = self.brain.record_decision(market, result)
                result['decision_file'] = decision_file

                # Scrie  i market intelligence
                market_stats = get_market_stats(market.get('id'), historical_data['trades_df']) if historical_data and historical_data.get('success') else None
                self.brain.record_market_intelligence(market, market_stats)
            except Exception as e:
                print(f"   WARNING Obsidian Brain write error: {e}")

            return result

        except Exception as e:
            print(f"   WARNING Swarm coordination error: {e}")
            self.metrics["failed_analyses"] += 1
            return {
                'market': market,
                'swarm_id': self.swarm_id,
                'decision': {
                    "decision": "SKIP",
                    "confidence_score": 0,
                    "bet_size_percent": 0,
                    "reasoning": f"Swarm coordination failed: {str(e)}",
                    "estimated_probability": 0.5
                },
                'swarm_metrics': self.get_metrics()
            }

    def _ruflo_orchestrator_synthesis(self, market, news_report, stats_report, memory_report, quant_report, bedrock_report, devils_report, debate_result=None):
        """
        Ruflo-enhanced orchestrator cu adaptive synthesis + debate layer.
        Folose te GPT-4o mini cu context  mbog it de swarm metrics + Quant + Debate.
        """
        try:
            # Calculeaz  swarm consensus (7 agen i acum: +Bedrock!)
            consensus_signals = self._calculate_swarm_consensus(
                news_report, stats_report, memory_report, quant_report, bedrock_report, devils_report
            )

            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                    "role": "system",
                    "content": """You are the Ruflo V3 Swarm Orchestrator - an advanced adaptive coordinator that synthesizes multi-agent analysis into optimal trading decisions. You employ:
- Adaptive topology optimization
- Real-time performance monitoring
- Consensus-based decision making
- Risk-aware bet sizing"""
                }, {
                    "role": "user",
                    "content": f"""
# Market Analysis via Ruflo Swarm

## Market Context
- **Question**: {market['question']}
- **Current YES Price**: {market['yes_price']} (implied probability: {market['yes_price']*100:.1f}%)
- **Volume 24h**: ${market['volume_24h']:,.0f}
- **Expiry**: {market['end_date']}

## Swarm Agent Reports

### 1. News Agent (Groq Llama 3.3 70B)
{json.dumps(news_report, indent=2)}

### 2. Stats Agent (GPT-4o mini)
{json.dumps(stats_report, indent=2)}

### 3. Memory Agent (Claude Haiku + Monte Carlo)
{json.dumps(memory_report, indent=2)}

### 4. Quant Agent (NVIDIA Llama 3.3 70B - Bayesian + EV)
{json.dumps(quant_report, indent=2)}

### 5. Amazon Bedrock Agent (Claude Haiku - FREE TIER Market Analyst)
{json.dumps(bedrock_report, indent=2)}

### 6. Devil's Advocate (Groq Llama)
{json.dumps(devils_report, indent=2)}

### 7. Debate Layer Result (Bull vs Bear vs Judge)
{json.dumps(debate_result, indent=2) if debate_result else "Debate layer not run"}

## Swarm Consensus Signals
{json.dumps(consensus_signals, indent=2)}

## Decision Framework
- Trade ONLY if `confidence_score > 70`
- SKIP if `risk_score > 85`
- Opportunity signal: Monte Carlo vs market price divergence > 10%
- Bet sizing: 1-3% (confidence 70-75%), 4-5% (76-82%), 6-8% (83-100%)

## Required Output (JSON only)
{{"decision": "YES/NO/SKIP", "confidence_score": 0-100, "bet_size_percent": 1-8, "reasoning": "synthesis of all agent inputs", "estimated_probability": 0.0-1.0, "swarm_agreement": 0.0-1.0}}
"""
                }]
            )

            result = parse_json(
                response.choices[0].message.content,
                required_fields=["decision", "confidence_score", "bet_size_percent", "estimated_probability"]
            )

            if result:
                # === KELLY CRITERION ANALYSIS ===
                from kelly_criterion import integrate_kelly_with_decision
                from trader import get_current_capital

                # Get actual capital instead of hardcoded $1000
                current_capital = get_current_capital()

                kelly_integration = integrate_kelly_with_decision(
                    decision=result,
                    market=market,
                    bankroll=current_capital
                )
                result['kelly_analysis'] = kelly_integration

                print(f"   OK Ruflo Orchestrator: {result.get('decision')} @ {result.get('confidence_score')}% confidence")
                print(f"   STATS Kelly vs Agent: {kelly_integration['kelly_bet_percent']:.1f}% vs {kelly_integration['original_bet_percent']:.1f}%")
                return result

        except Exception as e:
            print(f"   WARNING Ruflo orchestrator error: {e}")

        return {
            "decision": "SKIP",
            "confidence_score": 0,
            "bet_size_percent": 0,
            "reasoning": "Ruflo orchestrator synthesis failed",
            "estimated_probability": 0.5,
            "swarm_agreement": 0.0
        }

    def _calculate_swarm_consensus(self, news_report, stats_report, memory_report, quant_report, bedrock_report, devils_report):
        """Calculeaz  gradul de acord  ntre 7 agen i (inclusiv Bedrock!)."""

        # Extrage semnale de  ncredere
        news_confidence = news_report.get("confidence", 50) / 100.0
        stats_confidence = stats_report.get("confidence", 50) / 100.0
        memory_confidence = memory_report.get("confidence", 50) / 100.0
        quant_confidence = quant_report.get("confidence", 50) / 100.0 if quant_report else 0.5
        bedrock_confidence = bedrock_report.get("confidence", 50) / 100.0 if bedrock_report and bedrock_report.get('position') != 'SKIP' else 0.5
        devils_risk = devils_report.get("risk_score", 50) / 100.0

        # Calculeaz  agreement (1.0 = acord perfect, 0.0 = dezacord total)
        import numpy as np
        confidences = [news_confidence, stats_confidence, memory_confidence, quant_confidence, bedrock_confidence, 1.0 - devils_risk]
        agreement = 1.0 - np.std(confidences)

        # Calculeaz  sentiment agregat
        sentiment_map = {"positive": 1, "neutral": 0, "negative": -1}
        sentiment_score = sentiment_map.get(news_report.get("sentiment", "neutral"), 0)

        return {
            "agreement_score": round(agreement, 3),
            "avg_confidence": round(np.mean(confidences), 3),
            "sentiment_aggregate": sentiment_score,
            "risk_aggregate": round(devils_risk, 3),
            "consensus_strength": "strong" if agreement > 0.8 else "moderate" if agreement > 0.6 else "weak"
        }

    def get_metrics(self):
        """Returneaz  metricile curente ale swarm-ului."""
        return {
            "swarm_id": self.swarm_id,
            "total_analyses": self.metrics["total_analyses"],
            "success_rate": (
                self.metrics["successful_analyses"] / self.metrics["total_analyses"] * 100
                if self.metrics["total_analyses"] > 0 else 0
            ),
            "avg_confidence": round(self.metrics["avg_confidence"], 2),
            "decisions": self.metrics["decisions"]
        }

    def print_summary(self):
        """Afi eaz  un sumar al performan ei swarm-ului."""
        metrics = self.get_metrics()
        print(f"\n{'='*60}")
        print(f"  RUFLO SWARM METRICS")
        print(f"{'='*60}")
        print(f"Total Analyses:    {metrics['total_analyses']}")
        print(f"Success Rate:      {metrics['success_rate']:.1f}%")
        print(f"Avg Confidence:    {metrics['avg_confidence']}%")
        print(f"Decisions:")
        for decision, count in metrics['decisions'].items():
            print(f"  {decision:6s}: {count}")
        print(f"{'='*60}")


# ============================================
# API Public
# ============================================

# Instan  global  de swarm orchestrator
_swarm_orchestrator = None

def get_swarm_orchestrator():
    """Ob ine instan a singleton de swarm orchestrator."""
    global _swarm_orchestrator
    if _swarm_orchestrator is None:
        _swarm_orchestrator = RufloSwarmOrchestrator()
        _swarm_orchestrator.initialize_swarm()
    return _swarm_orchestrator

def analyze_market_ruflo(market, historical_data=None):
    """
    Analizeaz  o pia  folosind Ruflo swarm orchestration.

    Args:
        market: dict cu informa ii despre pia 
        historical_data: dict cu date istorice (op ional)

    Returns:
        dict cu rezultatul analizei swarm
    """
    orchestrator = get_swarm_orchestrator()
    return orchestrator.coordinate_analysis(market, historical_data)


# ============================================
# Test
# ============================================

if __name__ == "__main__":
    from markets import get_active_markets, filter_by_specialty

    print("  Testing Ruflo Swarm Orchestrator...\n")

    orchestrator = get_swarm_orchestrator()

    # Load historical data
    historical_data = load_historical_data()

    # Test with one market
    markets = get_active_markets(limit=50)
    filtered = filter_by_specialty(markets)

    if filtered:
        result = analyze_market_ruflo(filtered[0], historical_data)

        print(f"\n{'='*60}")
        print(f"STATS RUFLO SWARM ANALYSIS RESULT")
        print(f"{'='*60}")
        print(f"Market:      {result['market']['question'][:60]}")
        print(f"Decision:    {result['decision']['decision']}")
        print(f"Confidence:  {result['decision']['confidence_score']}%")
        print(f"Bet Size:    {result['decision']['bet_size_percent']}%")
        print(f"Reasoning:   {result['decision']['reasoning'][:100]}...")
        print(f"{'='*60}")

        orchestrator.print_summary()
    else:
        print("  No markets found for testing")
