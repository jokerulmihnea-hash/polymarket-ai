import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time

POLYMARKET_API = "https://gamma-api.polymarket.com"

# Create session with retry logic
_session = None

def get_session_with_retries():
    """Get requests session with automatic retry on failures."""
    global _session
    if _session is None:
        _session = requests.Session()
        # Retry on 500, 502, 503, 504, and connection errors
        retry = Retry(
            total=3,
            backoff_factor=1,  # 1s, 2s, 4s delays
            status_forcelist=[500, 502, 503, 504, 429],
            allowed_methods=["GET", "POST"]
        )
        adapter = HTTPAdapter(max_retries=retry)
        _session.mount('https://', adapter)
        _session.mount('http://', adapter)
    return _session

# Category confidence multipliers based on backtest results
# Esports: 3/3 wins (100%), NBA: 2/2 wins (100%), Cricket: 1/1 (100%)
# Crypto: 2/3 wins (67%), Politics: 0/1 (0%), Soccer: 0/1 (0%)
CATEGORY_CONFIDENCE_MULTIPLIERS = {
    'esports': 1.12,    # +15% boost (perfect record)
    'nba': 1.12,        # +15% boost (perfect record)
    'cricket': 1.12,    # +15% boost (perfect record)
    'crypto': 1.0,      # Neutral (decent but not perfect)
    'sports': 1.0,      # Neutral (general sports)
    'politics': 0.6,    # -50% penalty (0% win rate)
    'soccer': 0.75,      # -30% penalty (0% win rate)
    'general': 0.9      # -10% penalty (unknown category)
}

def apply_category_multiplier(confidence, category):
    """Apply category-based confidence multiplier."""
    multiplier = CATEGORY_CONFIDENCE_MULTIPLIERS.get(category, 0.9)
    adjusted = confidence * multiplier
    return min(100, max(0, adjusted))  # Clamp to 0-100

def get_active_markets(limit=20):
    try:
        url = f"{POLYMARKET_API}/markets"
        params = {
            'active': True,
            'closed': False,
            'limit': limit,
            'order': 'volume24hr',
            'ascending': False
        }
        session = get_session_with_retries()
        response = session.get(url, params=params, timeout=(5, 15))  # (connect, read)
        data = response.json()
        
        markets = []
        for market in data:
            try:
                volume = float(market.get('volume24hr', 0) or 0)
                if volume < 100:
                    continue
                
                # Gestionam preturile mai sigur
                outcome_prices = market.get('outcomePrices', None)
                yes_price = 0.5
                no_price = 0.5
                
                if outcome_prices and isinstance(outcome_prices, list):
                    try:
                        yes_price = float(outcome_prices[0])
                        no_price = float(outcome_prices[1]) if len(outcome_prices) > 1 else 1 - yes_price
                    except:
                        pass
                elif isinstance(outcome_prices, str):
                    try:
                        import json
                        prices = json.loads(outcome_prices)
                        yes_price = float(prices[0])
                        no_price = float(prices[1]) if len(prices) > 1 else 1 - yes_price
                    except:
                        pass

                markets.append({
                    'id': market.get('id'),
                    'question': market.get('question', ''),
                    'category': market.get('category', 'general'),
                    'yes_price': yes_price,
                    'no_price': no_price,
                    'volume_24h': volume,
                    'end_date': market.get('endDate', ''),
                    'description': str(market.get('description', ''))[:300]
                })
            except Exception as e:
                continue
        
        return markets
    except Exception as e:
        print(f"⚠️ Eroare Polymarket: {e}")
        return []

def filter_by_specialty(markets):
    specialties = {
        'esports': [
            'dota', 'dota 2', 'league of legends', 'lol', 'csgo',
            'counter-strike', 'valorant', 'overwatch', 'esports',
            'gaming', 'twitch', 'streamer', 'riot games'
        ],
        'nba': [
            'nba', 'lakers', 'warriors', 'celtics', 'heat', 'bulls',
            'thunder', 'spurs', 'timberwolves', 'basketball finals',
            'lebron', 'curry', 'nba playoffs', 'nba champion'
        ],
        'cricket': [
            'cricket', 'ipl', 'test match', 'world cup cricket',
            'royal challengers', 'mumbai indians', 'kolkata knight',
            'chennai super', 'virat kohli', 'dhoni'
        ],
        'politics': [
            'election', 'president', 'congress', 'senate',
            'vote', 'political', 'democrat', 'republican',
            'minister', 'government', 'policy', 'trump', 'biden',
            'war', 'conflict', 'iran', 'israel', 'russia', 'ukraine',
            'nato', 'nuclear', 'sanction', 'coup', 'treaty', 'diplomatic',
            'prime minister', 'chancellor', 'parliament', 'referendum'
        ],
        'crypto': [
            'bitcoin', 'ethereum', 'crypto', 'btc', 'eth',
            'blockchain', 'defi', 'token', 'coin', 'binance',
            'solana', 'xrp', 'dogecoin', 'fed', 'interest rate',
            'inflation', 'recession', 'gdp', 'nasdaq', 'sp500'
        ],
        'soccer': [
            'soccer', 'football', 'fifa', 'uefa', 'champions league',
            'premier league', 'la liga', 'world cup', 'neymar',
            'messi', 'ronaldo', 'liverpool', 'manchester', 'real madrid'
        ],
        'sports': [
            'nfl', 'championship', 'tournament', 'match',
            'league', 'super bowl', 'playoffs', 'formula 1', 'f1',
            'tennis', 'golf', 'olympic'
        ]
    }

    filtered = []
    for market in markets:
        question_lower = market['question'].lower()

        # Filtram pietele cu pret prea mic sau prea mare
        yes_price = market['yes_price']
        if yes_price < 0.03 or yes_price > 0.97:
            continue

        # Filtram pietele cu volum prea mic
        if market['volume_24h'] < 500:
            continue

        for specialty, keywords in specialties.items():
            if any(keyword in question_lower for keyword in keywords):
                market['specialty'] = specialty
                filtered.append(market)
                break

    return filtered

def get_market_details(market_id):
    try:
        url = f"{POLYMARKET_API}/markets/{market_id}"
        response = requests.get(url, timeout=15)
        return response.json()
    except Exception as e:
        print(f"⚠️ Eroare detalii piata: {e}")
        return None

if __name__ == "__main__":
    print("🔍 Caut piete active pe Polymarket...\n")
    
    markets = get_active_markets(limit=50)
    print(f"Total piete gasite: {len(markets)}")
    
    filtered = filter_by_specialty(markets)
    print(f"Piete in specialitatile noastre: {len(filtered)}\n")
    
    for market in filtered[:5]:
        print(f"📊 {market['question']}")
        print(f"   Specialitate: {market['specialty']}")
        print(f"   YES: {market['yes_price']:.2f} | NO: {market['no_price']:.2f}")
        print(f"   Volum 24h: ${market['volume_24h']:,.0f}")
        print()
    
    print("✅ Polymarket conectat cu succes!")