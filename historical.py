import requests
import json
import time
from datetime import datetime
from memory import init_db, save_lesson

POLYMARKET_API = "https://gamma-api.polymarket.com"

def get_resolved_markets(limit=100, offset=0):
    try:
        url = f"{POLYMARKET_API}/markets"
        params = {
            'closed': True,
            'limit': limit,
            'offset': offset,
            'order': 'volume',
            'ascending': False
        }
        response = requests.get(url, params=params, timeout=15)
        return response.json()
    except Exception as e:
        print(f"  Eroare: {e}")
        return []

def analyze_historical_market(market):
    question = market.get('question', '')
    yes_price_start = 0.5
    
    outcome_prices = market.get('outcomePrices', None)
    try:
        if isinstance(outcome_prices, list):
            yes_price_start = float(outcome_prices[0])
        elif isinstance(outcome_prices, str):
            prices = json.loads(outcome_prices)
            yes_price_start = float(prices[0])
    except:
        pass

    # Determinam daca a castigat YES sau NO
    winner = market.get('winner', '')
    resolved_yes = winner == 'Yes' or winner == '1' or winner == 'true'
    
    volume = float(market.get('volume', 0) or 0)
    
    return {
        'question': question,
        'yes_price': yes_price_start,
        'resolved_yes': resolved_yes,
        'volume': volume,
        'category': market.get('category', 'general')
    }

def extract_lessons(market_data):
    lessons = []
    yes_price = market_data['yes_price']
    resolved_yes = market_data['resolved_yes']
    volume = market_data['volume']
    question = market_data['question']

    # Lectie 1: Piete cu pret foarte mare/mic se rezolva conform asteptarilor
    if yes_price > 0.85 and resolved_yes:
        lessons.append({
            'lesson': f"Pietele cu YES > 85% se rezolva aproape intotdeauna YES. Merita tranzactionat cu sizing mare.",
            'type': 'high_confidence'
        })
    elif yes_price < 0.15 and not resolved_yes:
        lessons.append({
            'lesson': f"Pietele cu YES < 15% se rezolva aproape intotdeauna NO. Merita tranzactionat NO cu sizing mare.",
            'type': 'high_confidence'
        })

    # Lectie 2: Upset - piata cu pret mare a pierdut
    if yes_price > 0.70 and not resolved_yes:
        lessons.append({
            'lesson': f"Atentie: piete cu YES > 70% pot pierde uneori. Nu fi prea increzator pe piete geopolitice sau sportive.",
            'type': 'upset_warning'
        })

    # Lectie 3: Volum mare = mai predictibil
    if volume > 100000:
        accuracy = "YES" if resolved_yes else "NO"
        lessons.append({
            'lesson': f"Pietele cu volum mare (>${volume:,.0f}) tind sa se rezolve conform pretului pietei. Rezultat: {accuracy}",
            'type': 'volume_insight'
        })

    return lessons

def run_historical_training(max_markets=500):
    print(f"  Incep antrenamentul pe {max_markets} date istorice Polymarket...\n")

    init_db()
    
    total_markets = 0
    total_lessons = 0
    offset = 0
    batch_size = 100

    while total_markets < max_markets:
        print(f"  Descarc piete {offset}-{offset+batch_size}...")
        markets = get_resolved_markets(limit=batch_size, offset=offset)
        
        if not markets:
            print("Nu mai sunt piete disponibile.")
            break

        for market in markets:
            try:
                market_data = analyze_historical_market(market)
                lessons = extract_lessons(market_data)
                
                for lesson_data in lessons:
                    save_lesson(
                        lesson=lesson_data['lesson'],
                        market_type=market_data['category'] or 'general'
                    )
                    total_lessons += 1
                
                total_markets += 1
            except Exception as e:
                continue

        print(f"     Procesate: {total_markets} piete, {total_lessons} lectii extrase")
        offset += batch_size
        time.sleep(1)

    print(f"\n{'='*55}")
    print(f"  ANTRENAMENT COMPLET")
    print(f"{'='*55}")
    print(f"Piete analizate:  {total_markets}")
    print(f"Lectii invatate:  {total_lessons}")
    print(f"{'='*55}")
    print(f"\n  AI-ul a invatat din istoricul Polymarket!")

if __name__ == "__main__":
    import sys
    # Accept command line argument for number of markets
    num_markets = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    print(f"\n  INTENSIVE TRAINING: {num_markets} markets\n")
    run_historical_training(max_markets=num_markets)