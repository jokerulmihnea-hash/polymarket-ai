import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except:
    pass

import os
import json
import requests
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from groq import Groq
from memory import update_resolution, save_lesson, get_stats
from news import get_all_news, format_news_for_ai
from obsidian_brain import get_brain

load_dotenv(override=True)
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

CLAUDE_ACTIVE = False
try:
    from anthropic import Anthropic
    anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    CLAUDE_ACTIVE = True
except:
    pass

POLYMARKET_API = "https://gamma-api.polymarket.com"

def get_unresolved_predictions():
    import sqlite3
    conn = sqlite3.connect('polymarket_ai.db')
    c = conn.cursor()
    c.execute('''
        SELECT id, market_id, market_question, bot_probability,
               market_price, bet_amount, direction, timestamp,
               agents_report, reasoning
        FROM predictions
        WHERE resolved = 0
    ''')
    rows = c.fetchall()
    conn.close()
    return rows

def check_market_resolution(market_id):
    try:
        url = f"{POLYMARKET_API}/markets/{market_id}"
        response = requests.get(url, timeout=15)
        market = response.json()

        if market.get('closed') or market.get('resolved'):
            winner = market.get('winner', '')
            if winner in ['Yes', '1', 'true', 'TRUE']:
                return 1.0
            elif winner in ['No', '0', 'false', 'FALSE']:
                return 0.0
        return None
    except Exception as e:
        print(f"   ⚠️ Eroare verificare piata: {e}")
        return None

def get_current_news(question, specialty='general'):
    try:
        articles = get_all_news(topic=specialty, query=question)
        return format_news_for_ai(articles)
    except:
        return "Nu am putut obtine stirile curente."

def forensic_analysis(question, direction, won, pnl,
                      original_reasoning, original_agents,
                      current_news, original_news_sentiment):
    prompt = f"""Esti un agent de analiza forensica pentru un AI de trading.

Piata: {question}
Directia luata: {direction}
Rezultat: {'CASTIG' if won else 'PIERDERE'}
PnL: ${pnl:.2f}

Rationamentul original al AI-ului:
{original_reasoning}

Sentimentul stirilor la momentul deciziei:
{original_news_sentiment}

Stirile curente despre acelasi subiect:
{current_news}

Analizeaza forensic si raspunde la:
1. Ce informatii aveam corect la momentul deciziei?
2. Ce informatii ne-au lipsit sau am interpretat gresit?
3. Exista stiri noi care explica rezultatul?
4. Ce pattern specific sa evitam/cautam in viitor?
5. Lectia principala in 1-2 propozitii.

Fii specific si concret, nu generic."""

    try:
        if CLAUDE_ACTIVE:
            response = anthropic_client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )
            analysis = response.content[0].text
            agent_used = "Claude Haiku"
        else:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}]
            )
            analysis = response.choices[0].message.content
            agent_used = "GPT-4o mini"

        print(f"   🔬 Analiza forensica ({agent_used}):")
        print(f"   {analysis[:300]}...")
        return analysis

    except Exception as e:
        print(f"   ⚠️ Eroare analiza forensica: {e}")
        return None

def extract_lesson_from_forensics(forensic_text, won):
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{
                "role": "user",
                "content": f"""Din aceasta analiza forensica, extrage lectia principala:

{forensic_text}

Rezultat: {'CASTIG' if won else 'PIERDERE'}

Scrie DOAR lectia in 2 propozitii maxim, clara si specifica.
Format: "Lectie: [lectia ta here]"
"""
            }]
        )
        lesson = response.choices[0].message.content.strip()
        if "Lectie:" in lesson:
            lesson = lesson.split("Lectie:")[1].strip()
        return lesson
    except Exception as e:
        print(f"   ⚠️ Eroare extractie lectie: {e}")
        return "Lectie indisponibila."

def run_reflection_cycle():
    print(f"\n{'='*55}")
    print(f"🔄 CICLU REFLECTIE — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*55}")

    predictions = get_unresolved_predictions()
    print(f"Tranzactii neverificate: {len(predictions)}")

    if not predictions:
        print("Nu sunt tranzactii de verificat.")
        return

    resolved_count = 0
    wins = 0
    losses = 0

    for pred in predictions:
        id_, market_id, question, bot_prob, market_price, \
        bet_amount, direction, timestamp, agents_report, reasoning = pred

        print(f"\n🔍 Verific: {question[:50]}...")
        resolution = check_market_resolution(market_id)

        if resolution is None:
            print(f"   ⏳ Inca nu e rezolvata")
            continue

        won = (direction == 'YES' and resolution == 1.0) or \
              (direction == 'NO' and resolution == 0.0)

        pnl = bet_amount * (1/market_price - 1) if won else -bet_amount

        print(f"   {'✅ CASTIG' if won else '❌ PIERDERE'} | PnL: ${pnl:.2f}")

        # Obtinem stirile curente pentru comparatie
        print(f"   📰 Colectez stirile curente pentru comparatie...")
        current_news = get_current_news(question)

        # Extragem sentimentul original din raportul agentilor
        original_sentiment = "Necunoscut"
        try:
            agents = json.loads(agents_report) if agents_report else {}
            news_data = agents.get('news', {})
            original_sentiment = f"Sentiment: {news_data.get('sentiment', 'N/A')} | Confidence: {news_data.get('confidence', 'N/A')}% | Factori: {news_data.get('key_factors', [])}"
        except:
            pass

        # Analiza forensica completa
        print(f"   🔬 Rulez analiza forensica...")
        forensic = forensic_analysis(
            question=question,
            direction=direction,
            won=won,
            pnl=pnl,
            original_reasoning=reasoning or "Rationament indisponibil",
            original_agents=agents_report or "{}",
            current_news=current_news,
            original_news_sentiment=original_sentiment
        )

        # Extragem lectia din analiza forensica
        if forensic:
            lesson = extract_lesson_from_forensics(forensic, won)
        else:
            lesson = f"{'Tranzactie profitabila' if won else 'Tranzactie neprofitabila'} pe {question[:50]}"

        # Salvam in baza de date
        update_resolution(market_id, resolution, pnl, lesson)
        save_lesson(lesson, 'general')

        print(f"   📚 Lectie extrasa: {lesson}")

        # 🧠 Scrie lecția în Obsidian Brain
        try:
            brain = get_brain()
            trade_result = {
                'market_question': question,
                'decision': direction,
                'bet_size': (bet_amount / 1000) * 100,  # Convert to percentage
                'entry_price': market_price,
                'resolution': 'YES' if resolution == 1.0 else 'NO',
                'pnl': pnl,
                'specialty': 'general'
            }
            brain.record_lesson(trade_result, forensic if forensic else lesson)
            print(f"   🧠 Lectie salvata in Obsidian Brain")
        except Exception as e:
            print(f"   ⚠️ Eroare salvare in Obsidian: {e}")

        resolved_count += 1
        if won:
            wins += 1
        else:
            losses += 1

    # Rezumat final
    stats = get_stats()
    print(f"\n{'='*55}")
    print(f"📊 REZUMAT REFLECTIE")
    print(f"{'='*55}")
    print(f"Rezolvate acum:   {resolved_count}")
    print(f"Castiguri:        {wins}")
    print(f"Pierderi:         {losses}")
    print(f"Win rate total:   {(stats['wins']/stats['total']*100) if stats['total'] > 0 else 0:.1f}%")
    print(f"PnL total:        ${stats['total_pnl']:.2f}")
    print(f"Agenti folositi:  {'Claude Haiku + Groq' if CLAUDE_ACTIVE else 'GPT-4o mini + Groq'}")
    print(f"{'='*55}")

if __name__ == "__main__":
    run_reflection_cycle()