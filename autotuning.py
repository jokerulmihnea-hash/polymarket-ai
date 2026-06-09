import os
import sqlite3
import json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from groq import Groq

load_dotenv()
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Claude - activ doar daca are credite
CLAUDE_ACTIVE = False
try:
    from anthropic import Anthropic
    anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    CLAUDE_ACTIVE = True
except:
    pass

DB_NAME = 'polymarket_ai.db'

def get_performance_data():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        SELECT confidence_score, edge, bet_amount,
               direction, resolved, resolution, pnl,
               agents_report, market_question
        FROM predictions
        WHERE resolved = 1
        ORDER BY timestamp DESC
        LIMIT 100
    ''')
    rows = c.fetchall()
    conn.close()
    return rows

def get_current_settings():
    try:
        with open('settings.json', 'r') as f:
            return json.load(f)
    except:
        return {
            'confidence_threshold': 70,
            'max_bet_percent': 8,
            'min_bet_percent': 1,
            'min_edge': 0.05,
            'devils_advocate_threshold': 70,
            'groq_temperature': 0.7,
            'openai_temperature': 0.7,
            'claude_active': CLAUDE_ACTIVE,
            'agent_weights': {
                'news_groq': 0.25,
                'stats_gpt': 0.25,
                'memory_claude_or_gpt': 0.25,
                'devils_groq': 0.25
            },
            'last_updated': None,
            'total_adjustments': 0
        }

def save_settings(settings):
    settings['last_updated'] = datetime.now().isoformat()
    settings['total_adjustments'] = settings.get('total_adjustments', 0) + 1
    settings['claude_active'] = CLAUDE_ACTIVE
    with open('settings.json', 'w') as f:
        json.dump(settings, f, indent=2)
    print("✅ Setari salvate!")

def analyze_performance(data):
    if not data:
        return None

    total = len(data)
    wins = sum(1 for row in data if row[6] and row[6] > 0)
    win_rate = wins / total if total > 0 else 0
    total_pnl = sum(row[6] or 0 for row in data)

    high_conf = [r for r in data if r[0] and r[0] >= 80]
    med_conf = [r for r in data if r[0] and 70 <= r[0] < 80]
    low_conf = [r for r in data if r[0] and r[0] < 70]

    high_wr = sum(1 for r in high_conf if r[6] and r[6] > 0) / len(high_conf) if high_conf else 0
    med_wr = sum(1 for r in med_conf if r[6] and r[6] > 0) / len(med_conf) if med_conf else 0
    low_wr = sum(1 for r in low_conf if r[6] and r[6] > 0) / len(low_conf) if low_conf else 0

    agent_accuracy = {
        'news_groq': {'correct': 0, 'total': 0},
        'stats_gpt': {'correct': 0, 'total': 0},
        'memory_claude_or_gpt': {'correct': 0, 'total': 0},
        'devils_groq': {'correct': 0, 'total': 0}
    }

    for row in data:
        try:
            agents = json.loads(row[7]) if row[7] else {}
            won = row[6] and row[6] > 0

            news = agents.get('news', {})
            if news.get('sentiment'):
                agent_accuracy['news_groq']['total'] += 1
                if (news['sentiment'] == 'positive' and won) or \
                   (news['sentiment'] == 'negative' and not won):
                    agent_accuracy['news_groq']['correct'] += 1

            stats = agents.get('stats', {})
            if stats.get('estimated_probability'):
                agent_accuracy['stats_gpt']['total'] += 1
                prob = stats['estimated_probability']
                if (prob > 0.5 and won) or (prob < 0.5 and not won):
                    agent_accuracy['stats_gpt']['correct'] += 1

            memory = agents.get('memory', {})
            if memory.get('recommendation'):
                agent_accuracy['memory_claude_or_gpt']['total'] += 1
                if (memory['recommendation'] == 'proceed' and won) or \
                   (memory['recommendation'] == 'avoid' and not won):
                    agent_accuracy['memory_claude_or_gpt']['correct'] += 1

            devils = agents.get('devils', {})
            if devils.get('verdict'):
                agent_accuracy['devils_groq']['total'] += 1
                if (devils['verdict'] == 'safe' and won) or \
                   (devils['verdict'] == 'dangerous' and not won):
                    agent_accuracy['devils_groq']['correct'] += 1
        except:
            continue

    return {
        'total': total,
        'wins': wins,
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'high_conf_wr': high_wr,
        'med_conf_wr': med_wr,
        'low_conf_wr': low_wr,
        'agent_accuracy': agent_accuracy
    }

def adjust_agent_weights(perf, settings):
    weights = settings['agent_weights'].copy()
    accuracy = perf['agent_accuracy']

    scores = {}
    for agent, data in accuracy.items():
        if data['total'] > 0:
            scores[agent] = data['correct'] / data['total']
        else:
            scores[agent] = 0.25

    total_score = sum(scores.values())
    if total_score > 0:
        for agent in weights:
            weights[agent] = round(scores.get(agent, 0.25) / total_score, 3)

    return weights

def get_ai_recommendation(perf, settings):
    prompt = f"""Esti un sistem de autotuning pentru un AI de trading multi-agent pe Polymarket.

Agenti activi:
- Groq Llama 3.3 70B → Stiri & Avocat Diavol
- GPT-4o mini → Statistici & Orchestrator
- {'Claude Haiku' if CLAUDE_ACTIVE else 'GPT-4o mini (Claude inactiv)'} → Memorie & Monte Carlo

Performanta recenta:
- Total trades: {perf['total']}
- Win rate: {perf['win_rate']*100:.1f}%
- PnL total: ${perf['total_pnl']:.2f}
- Win rate confidence > 80%: {perf['high_conf_wr']*100:.1f}%
- Win rate confidence 70-80%: {perf['med_conf_wr']*100:.1f}%

Acuratete agenti:
- Groq (Stiri): {perf['agent_accuracy']['news_groq']['correct']}/{perf['agent_accuracy']['news_groq']['total']}
- GPT (Statistici): {perf['agent_accuracy']['stats_gpt']['correct']}/{perf['agent_accuracy']['stats_gpt']['total']}
- {'Claude' if CLAUDE_ACTIVE else 'GPT'} (Memorie): {perf['agent_accuracy']['memory_claude_or_gpt']['correct']}/{perf['agent_accuracy']['memory_claude_or_gpt']['total']}
- Groq (Avocat): {perf['agent_accuracy']['devils_groq']['correct']}/{perf['agent_accuracy']['devils_groq']['total']}

Setari curente:
- Confidence threshold: {settings['confidence_threshold']}%
- Max bet: {settings['max_bet_percent']}%
- Min bet: {settings['min_bet_percent']}%
- Devils threshold: {settings['devils_advocate_threshold']}%

Reguli:
- Win rate > 65% → poti creste max_bet cu 1% (max 10%)
- Win rate < 45% → scade max_bet cu 1%, creste threshold cu 5%
- High conf win rate > 75% → scade threshold cu 5% (min 60%)
- High conf win rate < 50% → creste threshold cu 5% (max 85%)
- Nu schimba mai mult de 2 parametri odata

Raspunde DOAR in JSON:
{{"confidence_threshold": 70, "max_bet_percent": 8, "min_bet_percent": 1, "devils_advocate_threshold": 70, "reasoning": "explicatie scurta"}}"""

    try:
        # Folosim GPT pentru decizia de autotuning
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        content = response.choices[0].message.content.strip()
        if "```" in content:
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        return json.loads(content.strip())
    except Exception as e:
        print(f"   ⚠️ Eroare AI recommendation: {e}")
        return None

def run_autotuning():
    print(f"\n{'='*55}")
    print(f"⚙️ AUTOTUNING MULTI-AGENT")
    print(f"{'='*55}")
    print(f"Agenti monitorizati:")
    print(f"   📰 Groq Llama → Stiri")
    print(f"   📊 GPT-4o mini → Statistici")
    print(f"   🧠 {'Claude Haiku' if CLAUDE_ACTIVE else 'GPT-4o mini'} → Memorie")
    print(f"   😈 Groq Llama → Avocat Diavol")
    print(f"   🎯 GPT-4o mini → Orchestrator")

    data = get_performance_data()
    settings = get_current_settings()

    if not data:
        print("\nNu sunt suficiente date pentru autotuning.")
        print("Setarile raman neschimbate:")
        print(f"   Confidence threshold: {settings['confidence_threshold']}%")
        print(f"   Max bet: {settings['max_bet_percent']}%")
        print(f"   Agent weights: {settings['agent_weights']}")
        save_settings(settings)
        return settings

    perf = analyze_performance(data)

    print(f"\n📊 Performanta recenta:")
    print(f"   Total trades:      {perf['total']}")
    print(f"   Win rate:          {perf['win_rate']*100:.1f}%")
    print(f"   PnL total:         ${perf['total_pnl']:.2f}")
    print(f"   High conf WR:      {perf['high_conf_wr']*100:.1f}%")
    print(f"   Med conf WR:       {perf['med_conf_wr']*100:.1f}%")

    print(f"\n🤖 Acuratete agenti:")
    for agent, acc in perf['agent_accuracy'].items():
        if acc['total'] > 0:
            wr = acc['correct'] / acc['total'] * 100
            print(f"   {agent}: {acc['correct']}/{acc['total']} ({wr:.1f}%)")

    # Ajustam weights bazat pe performanta
    new_weights = adjust_agent_weights(perf, settings)
    settings['agent_weights'] = new_weights

    print(f"\n⚖️ Weights ajustate:")
    for agent, weight in new_weights.items():
        print(f"   {agent}: {weight:.3f}")

    # Obtinem recomandare AI
    print(f"\n🧠 Analizez cu AI...")
    recommendation = get_ai_recommendation(perf, settings)

    if recommendation:
        old_threshold = settings['confidence_threshold']
        old_max_bet = settings['max_bet_percent']

        settings['confidence_threshold'] = recommendation.get('confidence_threshold', old_threshold)
        settings['max_bet_percent'] = recommendation.get('max_bet_percent', old_max_bet)
        settings['min_bet_percent'] = recommendation.get('min_bet_percent', settings['min_bet_percent'])
        settings['devils_advocate_threshold'] = recommendation.get('devils_advocate_threshold', settings['devils_advocate_threshold'])

        print(f"\n📈 Ajustari recomandate:")
        print(f"   Confidence: {old_threshold}% → {settings['confidence_threshold']}%")
        print(f"   Max bet: {old_max_bet}% → {settings['max_bet_percent']}%")
        print(f"   Motiv: {recommendation.get('reasoning', 'N/A')}")

    save_settings(settings)

    print(f"\n{'='*55}")
    print(f"✅ Autotuning complet!")
    print(f"   Claude activ: {'DA' if CLAUDE_ACTIVE else 'NU (adauga credite)'}")
    print(f"{'='*55}")

    return settings

if __name__ == "__main__":
    run_autotuning()