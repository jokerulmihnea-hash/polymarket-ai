"""
Obsidian Brain Integration - Memoria persistentă a sistemului Polymarket AI

Acest modul integrează Obsidian ca "creier extern" pentru:
1. Istoricul deciziilor (de ce am ales YES/NO/SKIP)
2. Lecții învățate din tranzacții (reflection logs)
3. Pattern-uri identificate de Ruflo swarm
4. Analiza piețelor (market intelligence)
5. Jurnal zilnic cu metrici

Obsidian devine "memoria de lucru" pe care AI-ul o citește și scrie activ.
"""

import os
import json
from datetime import datetime, timedelta
from pathlib import Path

# Calea către Obsidian vault
OBSIDIAN_VAULT = Path.home() / "Documents" / "obsidian-vault" / "Polymarket-AI"

class ObsidianBrain:
    """
    Interfață pentru memoria persistentă în Obsidian.
    Sistemul AI scrie și citește din vault ca dintr-un creier extern.
    """

    def __init__(self, vault_path=None):
        self.vault_path = Path(vault_path) if vault_path else OBSIDIAN_VAULT
        self.decisions_path = self.vault_path / "Decisions"
        self.lessons_path = self.vault_path / "Lessons"
        self.markets_path = self.vault_path / "Markets"
        self.patterns_path = self.vault_path / "Patterns"
        self.journal_path = self.vault_path / "Daily-Journal"
        self.swarm_path = self.vault_path / "Swarm-Analysis"

        # Creează directoarele dacă nu există
        for path in [self.decisions_path, self.lessons_path, self.markets_path,
                     self.patterns_path, self.journal_path, self.swarm_path]:
            path.mkdir(parents=True, exist_ok=True)

        print(f"   OK Obsidian Brain initialized at: {self.vault_path}")

    # ============================================
    # 1. DECISIONS - Istoricul deciziilor
    # ============================================

    def record_decision(self, market, swarm_result):
        """
        Înregistrează o decizie în Obsidian cu contextul complet.

        Fiecare decizie devine un fișier Markdown legat de piață, swarm și agenți.
        """
        # swarm_result ARE decizia ca dict direct, nu nested
        decision_str = swarm_result.get('decision', 'SKIP')
        # Safeguard: asigură că decision e string
        if isinstance(decision_str, dict):
            decision_str = decision_str.get('direction', 'SKIP')
        if not isinstance(decision_str, str):
            decision_str = 'SKIP'

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        market_slug = self._sanitize_filename(market['question'][:50])
        filename = f"{timestamp}_{decision_str}_{market_slug}.md"

        # Extrage date despre agenți
        news = swarm_result.get('news_report', {})
        stats = swarm_result.get('stats_report', {})
        memory = swarm_result.get('memory_report', {})
        devils = swarm_result.get('devils_report', {})

        # Safeguard: asigură că specialty e string
        specialty_value = market.get('specialty', 'general')
        if isinstance(specialty_value, dict):
            specialty_value = specialty_value.get('category', 'general')
        if not isinstance(specialty_value, str):
            specialty_value = 'general'

        # Pre-format strings for f-string
        decision_lower = decision_str.lower() if isinstance(decision_str, str) else 'skip'

        content = f"""---
date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
decision: {decision_str}
confidence: {swarm_result.get('confidence_score', 0)}%
bet_size: {swarm_result.get('bet_size_percent', 0)}%
market: "{market['question']}"
market_id: {market.get('id', 'unknown')}
yes_price: {market['yes_price']}
volume_24h: ${market['volume_24h']:,.0f}
specialty: {specialty_value}
swarm_id: {swarm_result.get('swarm_id', 'unknown')}
tags:
  - decision
  - {decision_lower}
  - {specialty_value}
---

# Decision: {decision_str} @ {swarm_result.get('confidence_score', 0)}% Confidence

## 🎯 Market Question
**{market['question']}**

- **Current YES Price**: {market['yes_price']} ({market['yes_price']*100:.1f}% implied probability)
- **Volume 24h**: ${market['volume_24h']:,.0f}
- **Expiry**: {market.get('end_date', 'N/A')}
- **Specialty**: {specialty_value}

## 🤖 Ruflo Swarm Analysis

### Final Decision
- **Action**: {decision_str}
- **Confidence**: {swarm_result.get('confidence_score', 0)}%
- **Bet Size**: {swarm_result.get('bet_size_percent', 0)}%
- **Estimated Probability**: {swarm_result.get('estimated_probability', 0):.3f}
- **Swarm Agreement**: {swarm_result.get('swarm_agreement', 0):.3f}

### Reasoning
{swarm_result.get('reasoning', 'No reasoning provided')}

## 📊 Individual Agent Reports

### 1. News Agent (Groq Llama 3.3 70B)
- **Sentiment**: {news.get('sentiment', 'N/A')}
- **Confidence**: {news.get('confidence', 0)}%
- **Summary**: {news.get('summary', 'No summary available')}
- **Key Factors**:
{self._format_list(news.get('key_factors', []))}

### 2. Stats Agent (GPT-4o mini + poly_data)
- **Estimated Probability**: {stats.get('estimated_probability', 0):.3f}
- **Confidence**: {stats.get('confidence', 0)}%
- **Risk Level**: {stats.get('risk_level', 'unknown')}
- **Reasoning**: {stats.get('reasoning', 'N/A')}

### 3. Memory Agent (Claude Haiku + Monte Carlo)
- **Recommendation**: {memory.get('recommendation', 'N/A')}
- **Confidence**: {memory.get('confidence', 0)}%
- **Monte Carlo Probability**: {memory.get('monte_carlo_probability', 0):.3f}
- **Reasoning**: {memory.get('reasoning', 'N/A')}

### 4. Devil's Advocate (Groq Llama)
- **Risk Score**: {devils.get('risk_score', 0)}/100
- **Verdict**: {devils.get('verdict', 'N/A')}
- **Risks Identified**:
{self._format_list(devils.get('risks', []))}
- **Reasoning**: {devils.get('reasoning', 'N/A')}

## 📊 Kelly Criterion Analysis

{self._format_kelly_analysis(swarm_result.get('kelly_analysis', {}))}

## 🔍 External Data Sources (Public APIs)
{self._format_external_apis(swarm_result.get('external_apis', []))}

## 🔗 Links
- [[{self._get_market_note_name(market)}|Market Analysis]]
- [[Swarm-{swarm_result.get('swarm_id', 'unknown')}|Swarm Session]]
- [[Daily-Journal/{datetime.now().strftime("%Y-%m-%d")}|Today's Journal]]

## 📝 Tags
#polymarket #ai-trading #{decision_lower} #{specialty_value}
"""

        filepath = self.decisions_path / filename
        filepath.write_text(content, encoding='utf-8')
        print(f"   📝 Decision recorded: {filename}")

        return str(filepath)

    # ============================================
    # 2. LESSONS - Învățături din reflection
    # ============================================

    def record_lesson(self, trade_result, reflection_analysis):
        """
        Scrie o lecție învățată după ce o piață s-a rezolvat.
        Reflection agent-ul analizează ce a mers bine/prost.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        market_slug = self._sanitize_filename(trade_result.get('market_question', 'unknown')[:50])
        outcome = "WIN" if trade_result.get('pnl', 0) > 0 else "LOSS"
        filename = f"{timestamp}_{outcome}_{market_slug}.md"

        content = f"""---
date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
outcome: {outcome}
pnl: ${trade_result.get('pnl', 0):.2f}
market: "{trade_result.get('market_question', 'N/A')}"
specialty: {trade_result.get('specialty', 'general')}
tags:
  - lesson
  - reflection
  - {outcome.lower()}
  - {trade_result.get('specialty', 'general')}
---

# Lesson Learned: {outcome} (${trade_result.get('pnl', 0):.2f})

## 🎯 Market
**{trade_result.get('market_question', 'N/A')}**

## 💰 Trade Details
- **Decision**: {trade_result.get('decision', 'N/A')}
- **Bet Size**: {trade_result.get('bet_size', 0)}%
- **Entry Price**: {trade_result.get('entry_price', 0):.3f}
- **Exit/Resolution**: {trade_result.get('resolution', 'N/A')}
- **P&L**: ${trade_result.get('pnl', 0):.2f}

## 🔍 Reflection Analysis
{reflection_analysis}

## 💡 Key Takeaways
{self._extract_key_takeaways(reflection_analysis)}

## 🔗 Related
- [[Decisions/{trade_result.get('decision_file', 'unknown')}|Original Decision]]
- [[Patterns/Success-Patterns|Success Patterns]] (if WIN)
- [[Patterns/Failure-Patterns|Failure Patterns]] (if LOSS)

## 📝 Tags
#lesson #reflection #{outcome.lower()} #{trade_result.get('specialty', 'general')}
"""

        filepath = self.lessons_path / filename
        filepath.write_text(content, encoding='utf-8')
        print(f"   📚 Lesson recorded: {filename}")

        return str(filepath)

    # ============================================
    # 3. PATTERNS - Pattern-uri Ruflo swarm
    # ============================================

    def record_swarm_pattern(self, pattern_type, pattern_data):
        """
        Înregistrează un pattern identificat de Ruflo swarm.
        Ex: "Markets cu high volume + low confidence → SKIP"
        """
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"{timestamp}_{pattern_type}.md"

        content = f"""---
date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
pattern_type: {pattern_type}
frequency: {pattern_data.get('frequency', 0)}
success_rate: {pattern_data.get('success_rate', 0):.1f}%
tags:
  - pattern
  - swarm-learning
  - {pattern_type}
---

# Swarm Pattern: {pattern_type}

## 📊 Pattern Statistics
- **Frequency**: Observed {pattern_data.get('frequency', 0)} times
- **Success Rate**: {pattern_data.get('success_rate', 0):.1f}%
- **Avg Confidence**: {pattern_data.get('avg_confidence', 0):.1f}%
- **Avg P&L**: ${pattern_data.get('avg_pnl', 0):.2f}

## 🔍 Pattern Description
{pattern_data.get('description', 'No description available')}

## 📈 When This Pattern Applies
{self._format_list(pattern_data.get('conditions', []))}

## 🎯 Recommended Action
{pattern_data.get('recommendation', 'No recommendation available')}

## 📝 Examples
{self._format_examples(pattern_data.get('examples', []))}

## 🔗 Related
- [[Patterns/All-Patterns|All Patterns Index]]
- [[Lessons/|Related Lessons]]

## 📝 Tags
#pattern #swarm-learning #{pattern_type}
"""

        filepath = self.patterns_path / filename
        filepath.write_text(content, encoding='utf-8')
        print(f"   🧩 Pattern recorded: {filename}")

        return str(filepath)

    # ============================================
    # 4. DAILY JOURNAL - Jurnal zilnic
    # ============================================

    def update_daily_journal(self, cycle_stats):
        """
        Actualizează jurnalul zilnic cu statistici din ciclul curent.
        Un singur fișier pe zi, actualizat după fiecare ciclu.
        """
        today = datetime.now().strftime("%Y-%m-%d")
        filename = f"{today}.md"
        filepath = self.journal_path / filename

        # Citește conținutul existent sau creează header nou
        if filepath.exists():
            existing_content = filepath.read_text(encoding='utf-8')
            # Adaugă entry nou la sfârșit
            new_entry = self._format_cycle_entry(cycle_stats)
            content = existing_content + "\n" + new_entry
        else:
            # Creează jurnal nou pentru ziua curentă
            content = self._create_daily_journal_template(today, cycle_stats)

        filepath.write_text(content, encoding='utf-8')
        print(f"   📖 Daily journal updated: {filename}")

        return str(filepath)

    def _create_daily_journal_template(self, date, cycle_stats):
        """Creează template pentru jurnal zilnic nou."""
        return f"""---
date: {date}
total_cycles: 1
total_trades: {cycle_stats.get('trades_made', 0)}
win_rate: {cycle_stats.get('win_rate', 0):.1f}%
pnl: ${cycle_stats.get('pnl', 0):.2f}
tags:
  - journal
  - daily
  - trading
---

# Daily Journal: {date}

## 📊 Summary
- **Total Cycles**: 1
- **Markets Analyzed**: {cycle_stats.get('markets_analyzed', 0)}
- **Trades Made**: {cycle_stats.get('trades_made', 0)}
- **Win Rate**: {cycle_stats.get('win_rate', 0):.1f}%
- **P&L**: ${cycle_stats.get('pnl', 0):.2f}

## 🕐 Cycle Log

### Cycle 1 - {datetime.now().strftime("%H:%M:%S")}
{self._format_cycle_entry(cycle_stats)}

## 🔗 Related
- [[Daily-Journal/{(datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")}|Yesterday's Journal]]
- [[Decisions/|Today's Decisions]]
- [[Lessons/|Recent Lessons]]

## 📝 Tags
#journal #daily #trading #{date}
"""

    def _format_cycle_entry(self, stats):
        """Formatează entry pentru un ciclu."""
        return f"""
**Markets Analyzed**: {stats.get('markets_analyzed', 0)}
**Trades Made**: {stats.get('trades_made', 0)}
**Decisions**: YES: {stats.get('decisions', {}).get('YES', 0)}, NO: {stats.get('decisions', {}).get('NO', 0)}, SKIP: {stats.get('decisions', {}).get('SKIP', 0)}
**Swarm Confidence**: {stats.get('swarm_avg_confidence', 0):.1f}%
**Notes**: {stats.get('notes', 'No special notes')}
"""

    # ============================================
    # 5. MARKET INTELLIGENCE - Analiza piețelor
    # ============================================

    def record_market_intelligence(self, market, historical_stats=None):
        """
        Creează/actualizează fișier pentru o piață specifică.
        Include istoricul analizelor, date poly_data, pattern-uri.
        """
        market_slug = self._sanitize_filename(market['question'][:50])
        filename = f"{market.get('id', market_slug)}.md"
        filepath = self.markets_path / filename

        # Dacă există, adaugă la istoric
        analysis_history = ""
        if filepath.exists():
            existing = filepath.read_text(encoding='utf-8')
            # Extrage secțiunea de istoric
            if "## 📜 Analysis History" in existing:
                analysis_history = existing.split("## 📜 Analysis History")[1]

        content = f"""---
date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
market_id: {market.get('id', 'unknown')}
question: "{market['question']}"
yes_price: {market['yes_price']}
volume_24h: ${market['volume_24h']:,.0f}
specialty: {market.get('specialty', 'general')}
tags:
  - market
  - {market.get('specialty', 'general')}
  - intelligence
---

# Market: {market['question']}

## 📊 Current State
- **YES Price**: {market['yes_price']} ({market['yes_price']*100:.1f}% implied probability)
- **NO Price**: {market.get('no_price', 1-market['yes_price'])}
- **Volume 24h**: ${market['volume_24h']:,.0f}
- **Expiry**: {market.get('end_date', 'N/A')}
- **Specialty**: {market.get('specialty', 'general')}

## 📈 Historical Data (poly_data)
{self._format_historical_stats(historical_stats) if historical_stats else 'No historical data available'}

## 📜 Analysis History
{analysis_history}

### Analysis {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- Analyzed by Ruflo Swarm
- Price at analysis: {market['yes_price']}
- Volume: ${market['volume_24h']:,.0f}

## 🔗 Related
- [[Decisions/|Related Decisions]]
- [[Patterns/|Relevant Patterns]]

## 📝 Tags
#market #{market.get('specialty', 'general')} #intelligence
"""

        filepath.write_text(content, encoding='utf-8')
        print(f"   🗺️ Market intelligence updated: {filename}")

        return str(filepath)

    # ============================================
    # SEARCH & RETRIEVAL - Citește din brain
    # ============================================

    def search_similar_decisions(self, market_question, specialty=None, limit=5):
        """
        Caută decizii similare în istoric pentru a învăța din trecut.
        Folosește search bazat pe keywords din întrebare și specialty.
        Returnează și conținutul relevant, nu doar calea.
        """
        decisions = list(self.decisions_path.glob("*.md"))
        similar = []

        keywords = set(market_question.lower().split())

        for dec_path in decisions:
            try:
                content = dec_path.read_text(encoding='utf-8')
                filename_lower = dec_path.stem.lower()

                # Calculează scor de similaritate
                score = 0

                # Match keywords în filename
                score += sum(1 for kw in keywords if kw in filename_lower)

                # Match specialty
                if specialty and specialty.lower() in content.lower():
                    score += 2

                # Bonus pentru decizii YES/NO (mai interesante decât SKIP)
                if 'decision: YES' in content or 'decision: NO' in content:
                    score += 1

                if score > 0:
                    # Extrage decizia și confidence
                    decision = "SKIP"
                    confidence = 0
                    reasoning = ""

                    if 'decision:' in content:
                        dec_line = [l for l in content.split('\n') if l.startswith('decision:')][0]
                        decision = dec_line.split(':')[1].strip()

                    if 'confidence:' in content:
                        conf_line = [l for l in content.split('\n') if l.startswith('confidence:')][0]
                        confidence = int(conf_line.split(':')[1].strip().replace('%', ''))

                    if "### Reasoning" in content:
                        reasoning = content.split("### Reasoning")[1].split("##")[0].strip()

                    similar.append({
                        'path': str(dec_path),
                        'filename': dec_path.name,
                        'score': score,
                        'decision': decision,
                        'confidence': confidence,
                        'reasoning': reasoning[:200] if reasoning else "No reasoning available"
                    })
            except Exception as e:
                print(f"   ⚠️ Error reading decision {dec_path.name}: {e}")

        # Sortează după scor de similaritate
        similar.sort(key=lambda x: x['score'], reverse=True)

        return similar[:limit]

    def get_recent_lessons(self, specialty=None, limit=10):
        """
        Obține lecțiile recente învățate, opțional filtrate pe specialitate.
        Returnează și conținutul lecțiilor, nu doar calea.
        """
        lessons = sorted(self.lessons_path.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True)

        if specialty:
            # Filtrează pe specialitate din numele fișierului sau din conținut
            lessons = [l for l in lessons if specialty.lower() in l.stem.lower()]

        results = []
        for lesson_path in lessons[:limit]:
            try:
                content = lesson_path.read_text(encoding='utf-8')
                # Extrage key takeaways din conținut
                if "## 💡 Key Takeaways" in content:
                    takeaways = content.split("## 💡 Key Takeaways")[1].split("##")[0].strip()
                else:
                    # Fallback: primele 200 caractere
                    takeaways = content[:200] + "..."

                results.append({
                    'path': str(lesson_path),
                    'filename': lesson_path.name,
                    'takeaways': takeaways
                })
            except Exception as e:
                print(f"   ⚠️ Error reading lesson {lesson_path.name}: {e}")

        return results

    def get_successful_patterns(self, min_success_rate=70):
        """
        Obține toate pattern-urile cu success rate > threshold.
        Returnează și detalii despre pattern, nu doar calea.
        """
        patterns = list(self.patterns_path.glob("*.md"))
        successful = []

        for pattern_path in patterns:
            try:
                content = pattern_path.read_text(encoding='utf-8')
                # Extrage success_rate din frontmatter
                if 'success_rate:' in content:
                    rate_line = [l for l in content.split('\n') if 'success_rate:' in l][0]
                    rate = float(rate_line.split(':')[1].strip().replace('%', ''))

                    if rate >= min_success_rate:
                        # Extrage pattern type
                        pattern_type = "unknown"
                        if 'pattern_type:' in content:
                            type_line = [l for l in content.split('\n') if 'pattern_type:' in l][0]
                            pattern_type = type_line.split(':')[1].strip()

                        # Extrage descrierea pattern-ului
                        description = ""
                        if "## 🔍 Pattern Description" in content:
                            description = content.split("## 🔍 Pattern Description")[1].split("##")[0].strip()

                        successful.append({
                            'path': str(pattern_path),
                            'filename': pattern_path.name,
                            'success_rate': rate,
                            'pattern_type': pattern_type,
                            'description': description[:200] if description else "No description"
                        })
            except Exception as e:
                print(f"   ⚠️ Error reading pattern {pattern_path.name}: {e}")

        # Sortează după success rate
        successful.sort(key=lambda x: x['success_rate'], reverse=True)
        return successful

    # ============================================
    # HELPER METHODS
    # ============================================

    def _sanitize_filename(self, name):
        """Curăță numele de fișier de caractere invalide."""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '-')
        return name.strip()

    def _format_list(self, items):
        """Formatează o listă ca bullet points."""
        if not items:
            return "- None"
        return "\n".join([f"- {item}" for item in items])

    def _format_examples(self, examples):
        """Formatează exemple."""
        if not examples:
            return "No examples available"
        return "\n".join([f"- {ex}" for ex in examples])

    def _get_market_note_name(self, market):
        """Generează numele notei pentru o piață."""
        return self._sanitize_filename(f"{market.get('id', 'unknown')}")

    def _extract_key_takeaways(self, reflection):
        """Extrage takeaways din reflection analysis."""
        # Simplu: prima și ultima propoziție
        sentences = reflection.split('.')
        if len(sentences) >= 2:
            return f"- {sentences[0].strip()}\n- {sentences[-1].strip()}"
        return f"- {reflection[:200]}"

    def _format_historical_stats(self, stats):
        """Formatează statistici istorice din poly_data."""
        if not stats:
            return "No data available"

        return f"""
- **Total Trades**: {stats.get('total_trades', 0)}
- **Trades 24h**: {stats.get('trades_24h', 0)}
- **Total Volume**: ${stats.get('total_volume_usd', 0):,.0f}
- **Volume 24h**: ${stats.get('volume_24h_usd', 0):,.0f}
- **Avg Price**: {stats.get('avg_price', 0):.3f}
- **Last Price**: {stats.get('last_price', 0):.3f}
"""

    def _format_external_apis(self, apis):
        """Formatează lista de API-uri externe disponibile."""
        if not apis:
            return "No external APIs discovered for this market type."

        formatted = f"Found {len(apis)} relevant public APIs that could provide additional data:\n\n"
        for api in apis[:5]:  # Max 5 pentru a nu umple nota
            auth = "🔐 Requires API key" if api.get('auth_required') else "🔓 No authentication"
            formatted += f"- **{api['name']}**: {api['description']} ({auth})\n"

        if len(apis) > 5:
            formatted += f"\n_...and {len(apis) - 5} more APIs available_"

        return formatted

    def _format_kelly_analysis(self, kelly):
        """Formatează analiza Kelly Criterion."""
        if not kelly or not kelly.get('kelly_bet_percent'):
            return "Kelly Criterion analysis not available."

        has_edge = kelly.get('has_edge', False)
        edge = kelly.get('edge', 0)
        kelly_pct = kelly.get('kelly_bet_percent', 0)
        agent_pct = kelly.get('original_bet_percent', 0)
        kelly_type = kelly.get('full_kelly_result', {}).get('kelly_type', 'Unknown')

        status = "✅ EDGE CONFIRMED" if has_edge else "⚠️ NO MATHEMATICAL EDGE"

        formatted = f"""
**Mathematical Bet Sizing Analysis**

- **Status**: {status}
- **Edge**: {edge*100:+.2f}% (difference between estimated probability and market price)
- **Kelly Type**: {kelly_type}
- **Kelly Recommended**: {kelly_pct:.2f}%
- **Agent Recommended**: {agent_pct:.2f}%
- **Difference**: {kelly.get('difference_percent', 0):+.2f}%
- **Sizing Bias**: Kelly is {'MORE' if kelly.get('kelly_more_aggressive', False) else 'LESS'} aggressive than agent

**Interpretation**:
{self._interpret_kelly(kelly)}
"""
        return formatted

    def _interpret_kelly(self, kelly):
        """Generează interpretare pentru Kelly Criterion."""
        if not kelly.get('has_edge'):
            return "Kelly Criterion suggests SKIP - no mathematical edge detected. The agent's recommendation may be based on qualitative factors not captured by Kelly."

        edge = kelly.get('edge', 0)
        difference = kelly.get('difference_percent', 0)

        if abs(difference) < 1:
            return "Kelly and agent are aligned - high confidence in the sizing recommendation."
        elif kelly.get('kelly_more_aggressive'):
            return f"Kelly is more aggressive (+{difference:.1f}%). This suggests the mathematical edge ({edge*100:+.2f}%) is stronger than the agent's confidence indicates. Consider Kelly's sizing if you trust the probability estimate."
        else:
            return f"Kelly is more conservative ({difference:.1f}%). This suggests the agent may be overconfident relative to the mathematical edge. Kelly provides a safety margin against overexposure."


# ============================================
# API GLOBALĂ
# ============================================

_brain_instance = None

def get_brain():
    """Obține instanța singleton de Obsidian Brain."""
    global _brain_instance
    if _brain_instance is None:
        _brain_instance = ObsidianBrain()
    return _brain_instance


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("🧠 Testing Obsidian Brain Integration...\n")

    brain = get_brain()

    # Test: Record a mock decision
    mock_market = {
        'id': 'test-market-123',
        'question': 'Will Bitcoin reach $100k in 2026?',
        'yes_price': 0.65,
        'no_price': 0.35,
        'volume_24h': 500000,
        'specialty': 'crypto',
        'end_date': '2026-12-31'
    }

    mock_swarm_result = {
        'swarm_id': 'test-swarm-001',
        'news_report': {'sentiment': 'positive', 'confidence': 75, 'summary': 'Strong bullish sentiment', 'key_factors': ['Institutional adoption', 'ETF approval']},
        'stats_report': {'estimated_probability': 0.68, 'confidence': 80, 'risk_level': 'medium', 'reasoning': 'Technical indicators bullish'},
        'memory_report': {'recommendation': 'proceed', 'confidence': 70, 'monte_carlo_probability': 0.66, 'reasoning': 'Historical patterns support'},
        'devils_report': {'risk_score': 40, 'verdict': 'safe', 'risks': ['Market volatility', 'Regulatory uncertainty'], 'reasoning': 'Risks manageable'},
        'decision': {
            'decision': 'YES',
            'confidence_score': 78,
            'bet_size_percent': 5,
            'estimated_probability': 0.68,
            'swarm_agreement': 0.85,
            'reasoning': 'Strong consensus across all agents with manageable risks'
        }
    }

    brain.record_decision(mock_market, mock_swarm_result)

    print("\n✅ Test complete! Check your Obsidian vault:")
    print(f"   {brain.vault_path}")
