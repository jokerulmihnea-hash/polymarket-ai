import os
import re
import json
import random
import sys
from datetime import datetime, timedelta
from openai import OpenAI
from anthropic import Anthropic
from groq import Groq
from dotenv import load_dotenv
from memory import get_lessons, get_stats
from news import get_all_news, format_news_for_ai

# Load environment first
load_dotenv()

# Claude with Bedrock Fallback (auto-switch daca Claude out of credits!)
try:
    from claude_with_bedrock_fallback import get_claude_with_fallback
    claude_fallback = get_claude_with_fallback()
    CLAUDE_FALLBACK_AVAILABLE = claude_fallback.claude_available or claude_fallback.bedrock_available
    if CLAUDE_FALLBACK_AVAILABLE:
        print("   OK Claude with Bedrock Fallback active!")
except Exception as e:
    CLAUDE_FALLBACK_AVAILABLE = False
    claude_fallback = None
    print(f"   WARNING Claude fallback unavailable: {e}")

# NVIDIA DeepSeek client (uses OpenAI-compatible API)
NVIDIA_AVAILABLE = False
nvidia_client = None
try:
    nvidia_api_key = os.getenv("NVIDIA_API_KEY")
    if nvidia_api_key:
        nvidia_client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=nvidia_api_key
        )
        NVIDIA_AVAILABLE = True
        print("   OK NVIDIA DeepSeek API initialized")
    else:
        print("   NVIDIA API key not found")
except Exception as e:
    print(f"   NVIDIA DeepSeek API not available: {e}")

# Import Order Book Analysis
try:
    from polymarket_official_api import PolymarketAPI
    from orderbook_analysis import OrderBookAnalyzer
    ORDERBOOK_AVAILABLE = True
    orderbook_analyzer = OrderBookAnalyzer()
    print("   OK Order Book Analysis active")
except ImportError:
    ORDERBOOK_AVAILABLE = False
    print("   WARNING: Order Book Analysis not available")

# Importă API Discovery pentru surse suplimentare de date
sys.path.insert(0, '.claude-flow')
try:
    from api_discovery import get_api_discovery
    API_DISCOVERY_AVAILABLE = True
except:
    API_DISCOVERY_AVAILABLE = False
    print("⚠️ API Discovery nu este disponibil")

# Importă Intelligence Suite pentru surse externe avansate
try:
    from worldmonitor_intelligence import WorldMonitorIntel
    from bbc_news_scraper import BBCNewsScraper
    WORLDMONITOR_AVAILABLE = True
    worldmonitor_intel = WorldMonitorIntel()
    bbc_scraper = BBCNewsScraper()
    print("   OK WorldMonitor + BBC News Intelligence active")
except Exception as e:
    WORLDMONITOR_AVAILABLE = False
    print(f"   WARNING: External Intelligence unavailable: {e}")

# Smart Money Social Signals (pentru crypto markets)
try:
    from smart_money_scraper import SmartMoneyScraper
    SMART_MONEY_AVAILABLE = True
    smart_money_scraper = SmartMoneyScraper()
    print("   OK Smart Money Scraper active (Twitter/Reddit)")
except Exception as e:
    SMART_MONEY_AVAILABLE = False
    print(f"   WARNING: Smart Money Scraper unavailable: {e}")

def apply_time_decay(confidence, market_end_date=None):
    """
    Apply time decay penalty for distant resolution dates.

    Markets far in the future are less predictable.
    Based on backtest: long-term markets (Neymar World Cup, MicroStrategy) lost.

    Args:
        confidence: Base confidence score (0-100)
        market_end_date: Resolution date string or None

    Returns:
        Adjusted confidence with time decay applied

    Time decay schedule:
    - < 7 days: no penalty
    - 7-30 days: -5%
    - 30-90 days: -10%
    - 90-180 days: -20%
    - > 180 days: -30%
    """
    if not market_end_date:
        return confidence  # No date info, no penalty

    try:
        # Try parsing common date formats
        from dateutil import parser
        end_date = parser.parse(market_end_date)
    except:
        # If parsing fails, assume distant future (conservative)
        return confidence * 0.8

    # Calculate days until resolution
    days_until = (end_date - datetime.now()).days

    # Apply decay based on time horizon
    if days_until < 7:
        multiplier = 1.0     # No penalty
    elif days_until < 30:
        multiplier = 0.95    # -5%
    elif days_until < 90:
        multiplier = 0.90    # -10%
    elif days_until < 180:
        multiplier = 0.80    # -20%
    else:
        multiplier = 0.70    # -30%

    adjusted = confidence * multiplier
    return max(0, min(100, adjusted))  # Clamp to 0-100

load_dotenv(override=True)

# Fix pentru variabile de environment problematice
if os.getenv("OPENAI_BASE_URL") and "\n" in os.getenv("OPENAI_BASE_URL"):
    os.environ["OPENAI_BASE_URL"] = "https://api.openai.com/v1"
if os.getenv("OPENAI_MODEL") == "@cf/moonshotai/kimi-k2.6":
    os.environ.pop("OPENAI_MODEL", None)

# ============================================
# POLY_DATA - Historical Data Loading
# ============================================
def load_historical_data():
    """
    Încarcă datele istorice din poly_data_sync folosind Polars.

    Returns:
        dict cu:
        - trades_df: DataFrame Polars cu toate tranzacțiile
        - markets_df: DataFrame Polars cu toate piețele
        - success: bool
    """
    try:
        import polars as pl

        trades_path = "poly_data_sync/processed/trades.csv"
        markets_path = "poly_data_sync/markets.csv"

        if not os.path.exists(trades_path):
            print("   ⚠️ poly_data: trades.csv nu există încă")
            return {"trades_df": None, "markets_df": None, "success": False}

        # Încarcă tranzacțiile cu streaming pentru eficiență
        trades_df = pl.scan_csv(trades_path).collect(streaming=True)
        trades_df = trades_df.with_columns(
            pl.col("timestamp").str.to_datetime().alias("timestamp")
        )

        # Încarcă piețele cu schema override pentru token IDs mari
        markets_df = None
        if os.path.exists(markets_path):
            schema_overrides = {
                "token1": pl.Utf8,  # String, nu integer (token IDs sunt foarte mari)
                "token2": pl.Utf8
            }
            markets_df = pl.read_csv(markets_path, schema_overrides=schema_overrides)

        print(f"   ✅ poly_data: {len(trades_df)} tranzacții încărcate")
        return {"trades_df": trades_df, "markets_df": markets_df, "success": True}

    except Exception as e:
        print(f"   ⚠️ poly_data: eroare la încărcare - {e}")
        return {"trades_df": None, "markets_df": None, "success": False}

def get_market_stats(market_id, trades_df):
    """
    Extrage statistici despre o piață specifică din datele istorice.

    Args:
        market_id: ID-ul pieței
        trades_df: DataFrame Polars cu tranzacții

    Returns:
        dict cu statistici sau None
    """
    if trades_df is None:
        return None

    try:
        import polars as pl
        from datetime import datetime, timedelta

        # Filtrează tranzacțiile pentru piața curentă
        market_trades = trades_df.filter(pl.col("market_id") == market_id)

        if len(market_trades) == 0:
            return None

        # Calculează statistici
        now = datetime.now()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)

        trades_24h = market_trades.filter(pl.col("timestamp") >= last_24h)
        trades_7d = market_trades.filter(pl.col("timestamp") >= last_7d)

        stats = {
            "total_trades": len(market_trades),
            "trades_24h": len(trades_24h),
            "trades_7d": len(trades_7d),
            "total_volume_usd": float(market_trades["usd_amount"].sum()) if len(market_trades) > 0 else 0,
            "volume_24h_usd": float(trades_24h["usd_amount"].sum()) if len(trades_24h) > 0 else 0,
            "volume_7d_usd": float(trades_7d["usd_amount"].sum()) if len(trades_7d) > 0 else 0,
            "avg_price": float(market_trades["price"].mean()) if len(market_trades) > 0 else 0,
            "last_price": float(market_trades[-1]["price"]) if len(market_trades) > 0 else 0,
        }

        return stats

    except Exception as e:
        print(f"   ⚠️ poly_data: eroare la calcul statistici - {e}")
        return None

# Initializam toti clientii
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Claude - activ doar daca are credite
CLAUDE_ACTIVE = False
try:
    anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    CLAUDE_ACTIVE = True
except:
    print("⚠️ Claude inactiv - fara credite")

# ============================================
# PARSE JSON ROBUST - multiple fallback-uri
# ============================================
def parse_json(text, required_fields=None):
    """
    Parser JSON robust cu multiple strategii de extracție.
    
    Strategii (în ordine):
    1. Parse direct
    2. Extracție din bloc ```json ... ```
    3. Extracție din bloc ``` ... ```
    4. Regex: primul { ... } din text
    5. Curățare caractere invalide și retry
    
    Args:
        text: Textul brut de la LLM
        required_fields: Lista de câmpuri obligatorii (optional)
    
    Returns:
        dict sau None dacă toate strategiile eșuează
    """
    if not text or not isinstance(text, str):
        print("   ⚠️ parse_json: input gol sau invalid")
        return None

    text = text.strip()

    # Strategia 1: Parse direct
    try:
        result = json.loads(text)
        if isinstance(result, dict):
            return _validate_fields(result, required_fields)
    except (json.JSONDecodeError, ValueError):
        pass

    # Strategia 2: Extracție din bloc ```json ... ```
    try:
        match = re.search(r'```json\s*\n?(.*?)\n?\s*```', text, re.DOTALL)
        if match:
            result = json.loads(match.group(1).strip())
            if isinstance(result, dict):
                return _validate_fields(result, required_fields)
    except (json.JSONDecodeError, ValueError):
        pass

    # Strategia 3: Extracție din bloc ``` ... ``` (fara 'json')
    try:
        match = re.search(r'```\s*\n?(.*?)\n?\s*```', text, re.DOTALL)
        if match:
            candidate = match.group(1).strip()
            # Sari peste daca incepe cu 'json'
            if candidate.lower().startswith('json'):
                candidate = candidate[4:].strip()
            result = json.loads(candidate)
            if isinstance(result, dict):
                return _validate_fields(result, required_fields)
    except (json.JSONDecodeError, ValueError):
        pass

    # Strategia 4: Regex - primul obiect JSON { ... } din text
    try:
        # Gasim prima acolada deschisa si ultima inchisa
        start = text.index('{')
        # Numaram acoladele pentru a gasi perechea corecta
        depth = 0
        end = start
        for i in range(start, len(text)):
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        
        candidate = text[start:end]
        result = json.loads(candidate)
        if isinstance(result, dict):
            return _validate_fields(result, required_fields)
    except (json.JSONDecodeError, ValueError, IndexError):
        pass

    # Strategia 5: Curatare caractere problematice si retry
    try:
        # Inlocuim newline-uri in string-uri, trailing commas, etc.
        cleaned = text
        # Gasim JSON-ul
        start = cleaned.index('{')
        depth = 0
        end = start
        for i in range(start, len(cleaned)):
            if cleaned[i] == '{':
                depth += 1
            elif cleaned[i] == '}':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        
        candidate = cleaned[start:end]
        # Fix trailing commas inainte de } sau ]
        candidate = re.sub(r',\s*([}\]])', r'\1', candidate)
        # Fix single quotes -> double quotes (cu grija)
        candidate = candidate.replace("'", '"')
        
        result = json.loads(candidate)
        if isinstance(result, dict):
            return _validate_fields(result, required_fields)
    except (json.JSONDecodeError, ValueError, IndexError):
        pass

    print(f"   ⚠️ parse_json: TOATE strategiile au esuat. Text primit: {text[:200]}...")
    return None

def _validate_fields(data, required_fields):
    """Valideaza ca dict-ul contine campurile necesare."""
    if not required_fields:
        return data
    
    missing = [f for f in required_fields if f not in data]
    if missing:
        print(f"   ⚠️ parse_json: campuri lipsa: {missing}")
        # Returnam totusi datele - mai bine incomplete decat nimic
        return data
    
    return data

# ============================================
# GROQ LLAMA - Agent Stiri & Sentiment (cu Public APIs fallback)
# ============================================
def run_news_agent(market):
    try:
        topic = market.get('specialty', 'general')
        query = market['question']
        articles = get_all_news(topic=topic, query=query)
        news_text = format_news_for_ai(articles)

        # 🌍 WorldMonitor + BBC News Intelligence (pentru piețe geopolitice/news-heavy)
        external_intel = ""
        if WORLDMONITOR_AVAILABLE:
            try:
                # WorldMonitor pentru piețe geopolitice
                is_geopolitical = topic == 'politics' or any(
                    word in query.lower() for word in ['war', 'iran', 'israel', 'russia', 'ukraine', 'china', 'conflict', 'attack', 'military']
                )
                if is_geopolitical:
                    wm_data = worldmonitor_intel.get_geopolitical_context(query)
                    if wm_data.get('relevant'):
                        external_intel += f"\n\n🌍 WORLD MONITOR INTELLIGENCE:\n"
                        external_intel += f"- Keywords: {', '.join(wm_data['keywords'])}\n"
                        external_intel += f"- Summary: {wm_data['summary']}\n"
                        print(f"   🌍 WorldMonitor: {len(wm_data['intelligence'])} categories")

                # BBC News pentru toate piețele (coverage premium)
                bbc_data = bbc_scraper.get_relevant_news(query)
                if bbc_data.get('relevant') and bbc_data['articles']:
                    external_intel += f"\n\n📰 BBC NEWS ({len(bbc_data['articles'])} articles):\n"
                    for article in bbc_data['articles'][:3]:  # Top 3
                        external_intel += f"- {article['title']}\n"
                    print(f"   📰 BBC: {len(bbc_data['articles'])} articles")
            except Exception as e:
                print(f"   ⚠️ External Intel error: {e}")

        # 🔍 Îmbogățire cu Public APIs Discovery + Live Data
        api_context = external_intel
        if API_DISCOVERY_AVAILABLE:
            try:
                discovery = get_api_discovery()
                enrichment = discovery.enrich_market_analysis(market)
                if enrichment['apis_count'] > 0:
                    api_names = [api['name'] for api in enrichment['apis_available'][:3]]
                    api_context = f"\n\nAPI-uri externe disponibile: {', '.join(api_names)}"
                    print(f"   🔍 API Discovery: {enrichment['apis_count']} APIs găsite pentru {topic}")

                # 💰 Live Crypto Data (dacă este piață crypto)
                is_crypto = topic == 'crypto' or any(word in query.lower() for word in ['bitcoin', 'btc', 'crypto', 'ethereum', 'eth'])
                if is_crypto:
                    try:
                        from api_integrations import enrich_crypto_market
                        crypto_data = enrich_crypto_market(query)
                        if crypto_data and crypto_data.get('success'):
                            api_context += f"\n\n💰 DATE LIVE CRYPTO (CoinGecko):\n"
                            api_context += f"- Monedă: {crypto_data.get('coin', 'N/A')} ({crypto_data.get('symbol', 'N/A')})\n"
                            api_context += f"- Preț curent: ${crypto_data.get('current_price', 0):,.2f}\n"
                            if crypto_data.get('target_price'):
                                api_context += f"- Target preț: ${crypto_data.get('target_price', 0):,.2f}\n"
                                api_context += f"- Distanță până la target: {crypto_data.get('distance_percent', 0):+.2f}%\n"
                            api_context += f"- Schimbare 24h: {crypto_data.get('price_change_24h', 0):+.2f}%\n"
                            api_context += f"- Volum 24h: ${crypto_data.get('volume_24h', 0):,.0f}\n"
                            api_context += f"- Sentiment bullish: {crypto_data.get('sentiment_bullish', 0):.1f}%\n"
                            print(f"   💰 CoinGecko: ${crypto_data.get('current_price', 0):,.2f} ({crypto_data.get('distance_percent', 0):+.2f}% to target)")
                    except Exception as e:
                        print(f"   ⚠️ Crypto API error: {e}")

                    # 🐦 Smart Money Social Signals (Twitter + Reddit scraping pentru crypto)
                    if SMART_MONEY_AVAILABLE:
                        try:
                            # Twitter scraping (via Nitter - no API needed)
                            twitter_data = smart_money_scraper.scrape_twitter_for_market(query, hours_back=24)
                            if twitter_data.get('success') and twitter_data.get('total_tweets', 0) > 0:
                                api_context += f"\n\n🐦 SMART MONEY TWITTER (via scraping):\n"
                                api_context += f"- Total tweets: {twitter_data['total_tweets']}\n"
                                api_context += f"- Sentiment: {twitter_data['sentiment']['label']} ({twitter_data['sentiment']['score']:.2f})\n"
                                api_context += f"- Verified trader signals: {twitter_data['verified_trader_count']}\n"
                                if twitter_data.get('copy_signals'):
                                    api_context += f"- Top signal: {twitter_data['copy_signals'][0]['content'][:100]}\n"
                                print(f"   🐦 Twitter: {twitter_data['total_tweets']} tweets, sentiment={twitter_data['sentiment']['label']}")

                            # Reddit scraping (r/polymarket via old.reddit - no API needed)
                            reddit_data = smart_money_scraper.scrape_reddit_polymarket(query, limit=20)
                            if reddit_data.get('success') and reddit_data.get('total_posts', 0) > 0:
                                api_context += f"\n\n🔴 REDDIT r/polymarket (via scraping):\n"
                                api_context += f"- Total posts: {reddit_data['total_posts']}\n"
                                api_context += f"- Sentiment: {reddit_data['sentiment']['label']} ({reddit_data['sentiment']['score']:.2f})\n"
                                print(f"   🔴 Reddit: {reddit_data['total_posts']} posts, sentiment={reddit_data['sentiment']['label']}")
                        except Exception as e:
                            print(f"   ⚠️ Smart Money scraping error: {e}")

            except Exception as e:
                print(f"   ⚠️ API Discovery error: {e}")

        # Try Groq first, fallback to GPT if rate limit
        try:
            response = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{
                    "role": "user",
                    "content": f"""Esti un agent specializat in analiza stirilor pentru trading.

Piata: {market['question']}
Pret curent YES: {market['yes_price']}

Stiri relevante:
{news_text}
{api_context}

Analizeaza stirile si raspunde in JSON exact asa:
{{"sentiment": "positive/negative/neutral", "confidence": 0-100, "summary": "rezumat scurt", "key_factors": ["factor1", "factor2"]}}

Raspunde DOAR cu JSON, nimic altceva."""
                }]
            )
        except Exception as groq_error:
            if 'rate_limit' in str(groq_error).lower() or '429' in str(groq_error):
                print(f"   ⚠️ Groq rate limit → fallback la GPT-4o mini")
                response = openai_client.chat.completions.create(
                    model='gpt-4o-mini',
                    messages=[{
                        "role": "user",
                        "content": f"""Esti un agent specializat in analiza stirilor pentru trading.

Piata: {market['question']}
Pret curent YES: {market['yes_price']}

Stiri relevante:
{news_text}
{api_context}

Analizeaza stirile si raspunde in JSON exact asa:
{{"sentiment": "positive/negative/neutral", "confidence": 0-100, "summary": "rezumat scurt", "key_factors": ["factor1", "factor2"]}}

Raspunde DOAR cu JSON, nimic altceva."""
                    }]
                )
            else:
                raise groq_error

        result = parse_json(
            response.choices[0].message.content,
            required_fields=["sentiment", "confidence"]
        )
        if result:
            print(f"   📰 Groq Llama (Stiri): sentiment={result.get('sentiment')} confidence={result.get('confidence')}%")
            return result
    except Exception as e:
        print(f"   ⚠️ Eroare Groq: {e}")

    return {"sentiment": "neutral", "confidence": 50, "summary": "Analiza indisponibila", "key_factors": []}

# ============================================
# GPT-4o mini - Agent Statistici (cu poly_data + Kronos Hybrid)
# ============================================
def run_stats_agent(market, historical_data=None):
    try:
        # 📊 CRYPTO CHART ANALYSIS: Visual technical analysis for crypto markets
        chart_analysis = None

        # Only run chart analysis for crypto markets to avoid timeouts
        is_crypto_market = market.get('specialty', '').lower() == 'crypto' or any(
            crypto_word in market['question'].lower()
            for crypto_word in ['bitcoin', 'btc', 'ethereum', 'eth', 'crypto', 'solana', 'sol', 'xrp', 'cardano', 'ada', 'dogecoin', 'doge']
        )

        try:
            if is_crypto_market:
                from crypto_chart_analyzer import CryptoChartAnalyzer
                chart_analyzer = CryptoChartAnalyzer()
                chart_result = chart_analyzer.analyze_crypto_market(market['question'], days=90)
            else:
                chart_result = {'available': False}

            if chart_result['available']:
                chart_analysis = {
                    'trend': chart_result['vision_analysis']['trend'],
                    'confidence': chart_result['vision_analysis']['confidence'],
                    'recommendation': chart_result['vision_analysis']['recommendation'],
                    'rsi': chart_result['technical_data']['rsi'],
                    'current_price': chart_result['current_price'],
                    'analysis': chart_result['vision_analysis']['analysis']
                }
                print(f"   📊 Chart Vision: {chart_analysis['trend']} RSI={chart_analysis['rsi']:.1f} conf={chart_analysis['confidence']}%")
        except Exception as e:
            # Chart analysis optional - silently fallback
            pass

        # 📊 ORDER BOOK ANALYSIS (whale detection, spread, liquidity)
        orderbook_data = None
        if ORDERBOOK_AVAILABLE and market.get('id'):
            try:
                # Simplified order book fetch (mock pentru demo - needs real API)
                # În producție: poly_api.get_order_book(token_id)
                # Pentru demo: skip dacă nu avem API keys
                print(f"   📊 Order Book: Available but needs CLOB API integration")
            except Exception as e:
                pass

        # 🔮 KRONOS HYBRID: Try ML-powered forecast first
        kronos_signal = None
        try:
            from kronos_integration import KronosStatsAgent
            kronos_agent = KronosStatsAgent()

            # Mock historical prices (in production, fetch real data)
            historical_prices = [market['yes_price']] * 10  # Placeholder

            kronos_result = kronos_agent.analyze_market(market, historical_prices)
            if kronos_result['method'] != 'error':
                kronos_signal = {
                    'probability': kronos_result['probability'],
                    'confidence': kronos_result['confidence'],
                    'trend': kronos_result['trend'],
                    'method': kronos_result['method']
                }
                print(f"   🔮 Kronos: prob={kronos_signal['probability']:.3f} trend={kronos_signal['trend']} conf={kronos_signal['confidence']:.0f}%")
        except Exception as e:
            # Kronos optional - silently fallback to traditional
            pass

        # Încarcă date istorice despre piața curentă
        market_stats = None
        if historical_data and historical_data.get("success") and historical_data["trades_df"] is not None:
            market_stats = get_market_stats(market.get('id'), historical_data["trades_df"])

        # Construiește prompt-ul cu date istorice dacă sunt disponibile
        stats_section = ""
        if market_stats:
            stats_section = f"""
Date istorice (poly_data):
- Total tranzacții: {market_stats['total_trades']}
- Tranzacții 24h: {market_stats['trades_24h']}
- Volum total: ${market_stats['total_volume_usd']:,.0f}
- Volum 24h real: ${market_stats['volume_24h_usd']:,.0f}
- Preț mediu istoric: {market_stats['avg_price']:.3f}
- Ultimul preț: {market_stats['last_price']:.3f}
"""

        # Add chart analysis if available
        chart_section = ""
        if chart_analysis:
            chart_section = f"""

Analiză tehnică grafic (Claude Vision):
- Trend: {chart_analysis['trend']}
- RSI: {chart_analysis['rsi']:.1f} (overbought >70, oversold <30)
- Preț curent: ${chart_analysis['current_price']:,.2f}
- Recomandare: {chart_analysis['recommendation']}
- Confidence: {chart_analysis['confidence']}%

Analiză Claude Vision:
{chart_analysis['analysis'][:300]}...
"""

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{
                "role": "user",
                "content": f"""Esti un agent specializat in analiza statistica si tehnica.

Piata: {market['question']}
Pret YES: {market['yes_price']} (probabilitate implicita {market['yes_price']*100:.1f}%)
Pret NO: {market['no_price']}
Volum 24h (API): ${market['volume_24h']:,.0f}
Data expirare: {market['end_date']}
{stats_section}
{chart_section}

Analizeaza statistic si raspunde in JSON exact asa:
{{"estimated_probability": 0.0-1.0, "confidence": 0-100, "reasoning": "explicatie scurta", "risk_level": "low/medium/high"}}

Raspunde DOAR cu JSON, nimic altceva."""
            }]
        )

        result = parse_json(
            response.choices[0].message.content,
            required_fields=["estimated_probability", "confidence", "risk_level"]
        )
        if result:
            gpt_prob = result.get('estimated_probability', market['yes_price'])
            print(f"   📊 GPT (Statistici): prob={gpt_prob} risk={result.get('risk_level')}")

            # 🎯 HYBRID: Combine Kronos + GPT if both available
            if kronos_signal and kronos_signal['confidence'] > 50:
                # Weight by confidence
                kronos_weight = 0.6 if kronos_signal['confidence'] > 70 else 0.4
                gpt_weight = 1 - kronos_weight

                hybrid_prob = (kronos_signal['probability'] * kronos_weight) + (gpt_prob * gpt_weight)
                result['estimated_probability'] = hybrid_prob
                result['method'] = 'kronos_hybrid'
                print(f"   🎯 Hybrid: {hybrid_prob:.3f} (Kronos {kronos_weight:.0%} + GPT {gpt_weight:.0%})")

            return result
    except Exception as e:
        print(f"   ⚠️ Eroare GPT Stats: {e}")

    return {"estimated_probability": market['yes_price'], "confidence": 50, "reasoning": "Analiza indisponibila", "risk_level": "medium"}

# ============================================
# CLAUDE sau GPT-4o mini - Agent Memorie & Monte Carlo (cu poly_data + Obsidian Brain Reading)
# ============================================
def run_memory_agent(market, historical_data=None):
    try:
        lessons = get_lessons(market.get('specialty'))
        stats = get_stats()
        lessons_text = "\n".join(lessons) if lessons else "Nu exista lectii inca - primul trade."

        # Monte Carlo - 1000 simulari
        yes_price = market['yes_price']
        simulations = [1 if random.random() < yes_price else 0 for _ in range(1000)]
        monte_carlo_prob = sum(simulations) / len(simulations)

        # Date istorice despre piață (poly_data)
        market_stats = None
        historical_section = ""
        if historical_data and historical_data.get("success") and historical_data["trades_df"] is not None:
            market_stats = get_market_stats(market.get('id'), historical_data["trades_df"])
            if market_stats:
                historical_section = f"""
Date istorice despre această piață (poly_data):
- Total {market_stats['total_trades']} tranzacții, {market_stats['trades_24h']} în ultimele 24h
- Volum total: ${market_stats['total_volume_usd']:,.0f}, volum 24h: ${market_stats['volume_24h_usd']:,.0f}
- Preț mediu istoric: {market_stats['avg_price']:.3f}, ultimul preț: {market_stats['last_price']:.3f}
"""

        # 🧠 CITIRE ACTIVĂ din Obsidian Brain
        obsidian_context = ""
        try:
            from obsidian_brain import get_brain
            brain = get_brain()

            # 1. Caută decizii similare din trecut
            similar_decisions = brain.search_similar_decisions(
                market['question'],
                specialty=market.get('specialty'),
                limit=3
            )

            # 2. Obține lecții recente pentru specialitatea curentă
            recent_lessons = brain.get_recent_lessons(
                specialty=market.get('specialty'),
                limit=5
            )

            # 3. Obține pattern-uri de succes
            successful_patterns = brain.get_successful_patterns(min_success_rate=70)

            # Construiește context din Obsidian
            if similar_decisions or recent_lessons or successful_patterns:
                obsidian_context = "\n\n🧠 MEMORIE DIN OBSIDIAN BRAIN:\n"

                if similar_decisions:
                    obsidian_context += f"\nDecizii similare din trecut ({len(similar_decisions)}):\n"
                    for dec in similar_decisions:
                        obsidian_context += f"- {dec['decision']} @ {dec['confidence']}%: {dec['reasoning'][:100]}\n"

                if recent_lessons:
                    obsidian_context += f"\nLecții recente ({len(recent_lessons)}):\n"
                    for lesson in recent_lessons:
                        obsidian_context += f"- {lesson['takeaways'][:150]}\n"

                if successful_patterns:
                    obsidian_context += f"\nPattern-uri de succes (>{successful_patterns[0]['success_rate']:.0f}% success rate):\n"
                    for pattern in successful_patterns[:2]:  # Top 2
                        obsidian_context += f"- {pattern['pattern_type']}: {pattern['description'][:100]}\n"

                print(f"   🧠 Obsidian Brain: {len(similar_decisions)} decizii, {len(recent_lessons)} lecții, {len(successful_patterns)} pattern-uri")

        except Exception as e:
            print(f"   ⚠️ Obsidian Brain read warning: {e}")

        prompt = f"""Esti un agent specializat in memoria istorica si analiza probabilistica.

Piata curenta: {market['question']}
Specialitate: {market.get('specialty', 'general')}
Pret YES din piata: {yes_price}
Probabilitate Monte Carlo (1000 simulari): {monte_carlo_prob:.3f}
{historical_section}

Statistici generale:
- Total tranzactii: {stats['total']}
- Castiguri: {stats['wins']}
- Pierderi: {stats['losses']}
- PnL total: ${stats['total_pnl']:.2f}

Lectii invatate anterior (SQLite):
{lessons_text}
{obsidian_context}

IMPORTANT: Folosește memoria din Obsidian Brain pentru a învăța din deciziile și pattern-urile trecute!

Raspunde in JSON exact asa:
{{"recommendation": "proceed/caution/avoid", "confidence": 0-100, "reasoning": "explicatie", "monte_carlo_probability": {monte_carlo_prob:.3f}}}

Raspunde DOAR cu JSON, nimic altceva."""

        # Try Claude with Bedrock fallback first!
        if CLAUDE_FALLBACK_AVAILABLE:
            try:
                response_text = claude_fallback.generate(prompt, model='claude-haiku', max_tokens=500)
                result = parse_json(response_text, required_fields=["recommendation", "confidence"])

                # Check if using fallback
                if claude_fallback.is_using_fallback():
                    agent_name = "Amazon Bedrock Claude Haiku (FALLBACK)"
                    print(f"   INFO Using Bedrock fallback - Claude out of credits")
                else:
                    agent_name = "Claude Haiku"

                if result:
                    print(f"   🧠 {agent_name} (Memorie+MC): recommendation={result.get('recommendation')} confidence={result.get('confidence')}%")
                    return result
            except Exception as e:
                print(f"   WARNING Claude fallback error: {e}")

        # Fallback to GPT if Claude unavailable
        if not result:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}]
            )
            result = parse_json(
                response.choices[0].message.content,
                required_fields=["recommendation", "confidence"]
            )
            agent_name = "GPT-4o mini"

        if result:
            print(f"   🧠 {agent_name} (Memorie+MC): recommendation={result.get('recommendation')} confidence={result.get('confidence')}%")
            return result

    except Exception as e:
        print(f"   ⚠️ Eroare Memory Agent: {e}")

    return {"recommendation": "proceed", "confidence": 50, "reasoning": "Prima analiza", "monte_carlo_probability": market['yes_price']}

# ============================================
# NEW: ORDER BOOK AGENT
# ============================================
def run_orderbook_agent(market):
    """
    NEW AGENT: Order Book Analysis

    Analyzes order book for market pressure signals.
    Provides whale detection, spread analysis, and trading signals.
    """
    if not ORDERBOOK_AVAILABLE:
        return {
            'available': False,
            'signal': 'HOLD',
            'confidence': 0,
            'reasoning': 'Order book analysis not available'
        }

    try:
        # Initialize API
        api = PolymarketAPI()

        # Get token ID (try YES token first)
        tokens = market.get('tokens', [])
        if not tokens:
            return {
                'available': False,
                'signal': 'HOLD',
                'confidence': 0,
                'reasoning': 'No tokens found for market'
            }

        # Extract token ID
        token_id = None
        if isinstance(tokens, list) and len(tokens) > 0:
            if isinstance(tokens[0], dict):
                token_id = tokens[0].get('token_id')
            else:
                token_id = tokens[0]

        if not token_id:
            return {
                'available': False,
                'signal': 'HOLD',
                'confidence': 0,
                'reasoning': 'Invalid token ID format'
            }

        # Get market ID
        market_id = market.get('id') or market.get('market_id') or market.get('condition_id')

        # Analyze order book
        analysis = analyze_market_orderbook(api, market_id, token_id)

        if not analysis.get('valid'):
            return {
                'available': False,
                'signal': 'HOLD',
                'confidence': 0,
                'reasoning': analysis.get('error', 'Invalid order book')
            }

        # Extract trading signal
        signal = analysis['trading_signal']
        whales = analysis['whales']
        imbalance = analysis['imbalance']
        pressure = analysis['market_pressure']

        print(f"   📊 Order Book: signal={signal['signal_direction']} strength={signal['signal_strength']}/100 whales={whales['whales_detected']}")

        return {
            'available': True,
            'signal': signal['signal_direction'],  # BUY/SELL/HOLD
            'confidence': signal['signal_strength'],  # 0-100
            'reasoning': ', '.join(signal['reasons']),
            'actionable': signal['actionable'],
            'order_book_data': {
                'spread': analysis['spread'],
                'whales': whales,
                'imbalance': imbalance,
                'market_pressure': pressure,
                'support_resistance': analysis['support_resistance']
            }
        }

    except Exception as e:
        print(f"   ⚠️ Order Book Agent error: {e}")
        return {
            'available': False,
            'signal': 'HOLD',
            'confidence': 0,
            'reasoning': f'Error: {str(e)}'
        }

# ============================================
# NVIDIA DEEPSEEK - Quantitative Analyst (Agent 4 - NEW)
# ============================================
def run_quant_agent(market, news_report, stats_report, memory_report):
    """
    Quantitative Analyst using DeepSeek via NVIDIA API.

    Specializes in:
    - Advanced Monte Carlo simulations
    - Bayesian probability analysis
    - Game theory for prediction markets
    - Statistical modeling
    - Risk quantification
    """
    if not NVIDIA_AVAILABLE:
        print("   ⚠️ NVIDIA DeepSeek not available, using GPT fallback")
        # Fallback to GPT
        try:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                    "role": "user",
                    "content": f"""You are a quantitative analyst specializing in prediction markets.

Market: {market['question']}
Current YES price: {market['yes_price']} (implied probability {market['yes_price']*100:.1f}%)
Volume 24h: ${market['volume_24h']:,.0f}

News sentiment: {news_report.get('sentiment', 'N/A')}
Stats probability: {stats_report.get('estimated_probability', 0.5):.3f}
Memory lessons: {len(memory_report.get('lessons', []))} historical insights

Perform quantitative analysis:
1. Calculate Bayesian posterior probability given the evidence
2. Estimate market efficiency (is current price fair?)
3. Quantify risk using statistical measures
4. Recommend optimal bet size if any edge exists

Respond ONLY with JSON:
{{"estimated_probability": 0.0-1.0, "confidence": 0-100, "reasoning": "brief explanation", "market_efficiency": "efficient/underpriced/overpriced", "expected_value": -1.0-1.0}}"""
                }]
            )
            result = parse_json(
                response.choices[0].message.content,
                required_fields=["estimated_probability", "confidence"]
            )
            if result:
                print(f"   🔢 GPT Quant (fallback): prob={result.get('estimated_probability', 0.5):.3f} eff={result.get('market_efficiency', 'unknown')}")
                return result
        except Exception as e:
            print(f"   ⚠️ GPT Quant error: {e}")

        return {
            "estimated_probability": market['yes_price'],
            "confidence": 40,
            "reasoning": "Quant analysis unavailable",
            "market_efficiency": "unknown",
            "expected_value": 0
        }

    try:
        response = nvidia_client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",  # Meta Llama 3.3 70B via NVIDIA - fast and reliable
            messages=[{
                "role": "user",
                "content": f"""You are a quantitative analyst specializing in prediction markets and financial mathematics.

Market Question: {market['question']}
Current Market Price (YES): {market['yes_price']:.3f} (implied probability: {market['yes_price']*100:.1f}%)
Trading Volume (24h): ${market['volume_24h']:,.0f}
Expiration: {market.get('end_date', 'Unknown')}

Evidence from other agents:
- News Sentiment: {news_report.get('sentiment', 'neutral')} (confidence: {news_report.get('confidence', 50)}%)
- Statistical Analysis: P = {stats_report.get('estimated_probability', 0.5):.3f} (risk: {stats_report.get('risk_level', 'medium')})
- Historical Lessons: {len(memory_report.get('lessons', []))} relevant patterns

Your quantitative analysis tasks:
1. **Bayesian Analysis**: Calculate posterior probability P(event|evidence)
   - Prior: market price
   - Evidence: news sentiment + stats analysis
   - Compute weighted posterior

2. **Market Efficiency**: Assess if current price reflects true probability
   - Compare market price vs your estimate
   - Consider volume (liquidity proxy)
   - Identify mispricing if any

3. **Expected Value**: Calculate EV = (P_true * payout) - cost
   - If EV > 0: market is underpricing
   - If EV < 0: market is overpricing

4. **Risk Quantification**: Estimate variance and confidence intervals
   - What's the probability your estimate is wrong?
   - Downside risk vs upside potential

5. **Game Theory**: Consider other traders' incentives
   - Information asymmetry
   - Herding behavior
   - Smart money signals

Respond ONLY with JSON (no markdown, no explanation outside JSON):
{{
  "estimated_probability": 0.0-1.0,
  "confidence": 0-100,
  "reasoning": "quantitative explanation with math",
  "market_efficiency": "efficient/underpriced/overpriced",
  "expected_value": -1.0 to 1.0,
  "bayesian_update": "prior -> posterior calculation",
  "risk_assessment": "low/medium/high"
}}"""
            }],
            temperature=0.3,  # Low temperature for mathematical precision
            max_tokens=800
        )

        result = parse_json(
            response.choices[0].message.content,
            required_fields=["estimated_probability", "confidence", "market_efficiency"]
        )

        if result:
            print(f"   🔢 DeepSeek Quant: prob={result.get('estimated_probability', 0.5):.3f} eff={result.get('market_efficiency', 'unknown')} EV={result.get('expected_value', 0):+.2f}")
            return result

    except Exception as e:
        print(f"   ⚠️ DeepSeek Quant error: {e}")

    # Final fallback
    return {
        "estimated_probability": market['yes_price'],
        "confidence": 40,
        "reasoning": "Quant analysis failed",
        "market_efficiency": "unknown",
        "expected_value": 0
    }

# ============================================
# GROQ LLAMA - Avocatul Diavolului (Agent 5)
# ============================================
def run_devils_advocate(market, news_report, stats_report, memory_report):
    # Try Groq first, fallback to GPT if rate limit
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{
                "role": "user",
                "content": f"""Esti Avocatul Diavolului. Misiunea ta este sa gasesti TOATE motivele pentru a NU tranzactiona.

Piata: {market['question']}
Pret YES: {market['yes_price']}

Rapoartele celorlalti agenti:
- Groq Stiri: {json.dumps(news_report)}
- GPT Statistici: {json.dumps(stats_report)}
- Memorie+MC: {json.dumps(memory_report)}

Fii critic si sceptic, dar daca volumul pietei e mare si probabilitatea e clara, nu exagera riscurile. Raspunde in JSON exact asa:
{{"risk_score": 0-100, "risks": ["risc1", "risc2", "risc3"], "verdict": "safe/risky/dangerous", "reasoning": "explicatie"}}

Raspunde DOAR cu JSON, nimic altceva."""
            }]
        )
    except Exception as groq_error:
        if 'rate_limit' in str(groq_error).lower() or '429' in str(groq_error):
            print(f"   ⚠️ Groq rate limit → fallback la GPT-4o mini")
            try:
                response = openai_client.chat.completions.create(
                    model='gpt-4o-mini',
                    messages=[{
                        "role": "user",
                        "content": f"""Esti Avocatul Diavolului. Misiunea ta este sa gasesti TOATE motivele pentru a NU tranzactiona.

Piata: {market['question']}
Pret YES: {market['yes_price']}

Rapoartele celorlalti agenti:
- Stiri: {json.dumps(news_report)}
- Statistici: {json.dumps(stats_report)}
- Memorie: {json.dumps(memory_report)}

Fii critic si sceptic, dar daca volumul pietei e mare si probabilitatea e clara, nu exagera riscurile. Raspunde in JSON exact asa:
{{"risk_score": 0-100, "risks": ["risc1", "risc2", "risc3"], "verdict": "safe/risky/dangerous", "reasoning": "explicatie"}}

Raspunde DOAR cu JSON, nimic altceva."""
                    }]
                )
            except Exception as e:
                print(f"   ⚠️ Eroare GPT fallback: {e}")
                return {"risk_score": 50, "risks": ["Analiza indisponibila"], "verdict": "risky", "reasoning": "Eroare"}
        else:
            print(f"   ⚠️ Eroare Avocat Diavol: {groq_error}")
            return {"risk_score": 50, "risks": ["Analiza indisponibila"], "verdict": "risky", "reasoning": "Eroare"}

    try:
        result = parse_json(
            response.choices[0].message.content,
            required_fields=["risk_score", "verdict"]
        )
        if result:
            print(f"   😈 Devils Advocate: risk_score={result.get('risk_score')} verdict={result.get('verdict')}")
            return result
    except Exception as e:
        print(f"   ⚠️ Eroare parsare: {e}")

    return {"risk_score": 50, "risks": ["Analiza indisponibila"], "verdict": "risky", "reasoning": "Eroare"}

# ============================================
# GPT-4o mini - Orchestrator
# ============================================
def run_orchestrator(market, news_report, stats_report, memory_report, quant_report, devils_report, orderbook_report=None):
    try:
        # Build orderbook context
        orderbook_context = ""
        if orderbook_report and orderbook_report.get('available'):
            ob = orderbook_report
            orderbook_context = f"""
5. Order Book Analysis:
   - Signal: {ob['signal']} (strength: {ob['confidence']}/100)
   - Actionable: {ob['actionable']}
   - Reasoning: {ob['reasoning']}
   - Whales detected: {ob.get('order_book_data', {}).get('whales', {}).get('whales_detected', False)}
   - Market pressure: {ob.get('order_book_data', {}).get('market_pressure', {}).get('pressure_label', 'N/A')}
   - Order imbalance: {ob.get('order_book_data', {}).get('imbalance', {}).get('dominant_side', 'N/A')}"""

        # Import category multiplier
        from markets import apply_category_multiplier

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{
                "role": "user",
                "content": f"""Esti Orchestratorul - agentul principal care ia decizia finala de trading.

Piata: {market['question']}
Category: {market.get('specialty', 'general')}
Pret curent YES: {market['yes_price']}
Volum 24h: ${market['volume_24h']:,.0f}
End Date: {market.get('end_date_iso', 'Unknown')}

Rapoarte de la toti agentii (6 AI models):
1. Groq Llama (Stiri & Sentiment): {json.dumps(news_report)}
2. GPT-4o mini (Statistici + Chart Analysis): {json.dumps(stats_report)}
3. Memorie & Monte Carlo: {json.dumps(memory_report)}
4. DeepSeek Quant (Bayesian + EV + Game Theory): {json.dumps(quant_report)}
5. Avocat Diavol: {json.dumps(devils_report)}{orderbook_context}

Reguli stricte:
- Tranzactioneaza DOAR daca confidence_score > 65
- Daca risk_score > 85 → SKIP obligatoriu
- Daca Monte Carlo difera cu peste 10% de pretul pietei → oportunitate
- Daca Quant Expected Value > 0.1 → strong edge detected
- Daca Quant market_efficiency = "underpriced"/"overpriced" → follow Quant recommendation
- Daca Order Book signal = STRONG_BUY/STRONG_SELL + whales detected → +10 confidence boost
- Daca Order Book heavily imbalanced → follow dominant side
- Sizing: 1-3% la confidence 70-75%, 4-5% la 76-82%, 6-8% la 83-100%

CATEGORY PERFORMANCE (backtest validated):
- Esports: 100% win rate → PRIORITIZE
- NBA: 100% win rate → PRIORITIZE
- Cricket: 100% win rate → PRIORITIZE
- Crypto: 67% win rate → NEUTRAL
- Politics: 0% win rate → AVOID (require 85+ confidence)
- Soccer: 0% win rate → CAUTIOUS (require 80+ confidence)

TIME DECAY:
- Markets resolving >180 days: VERY RISKY (past failures)
- Markets resolving 90-180 days: HIGH RISK
- Markets resolving <30 days: PREFERRED

Raspunde in JSON exact asa:
{{"decision": "YES/NO/SKIP", "confidence_score": 0-100, "bet_size_percent": 1-8, "reasoning": "explicatie completa", "estimated_probability": 0.0-1.0}}

Raspunde DOAR cu JSON, nimic altceva."""
            }]
        )

        result = parse_json(
            response.choices[0].message.content,
            required_fields=["decision", "confidence_score", "bet_size_percent", "estimated_probability"]
        )
        if result:
            base_confidence = result.get('confidence_score', 0)

            # Apply category multiplier
            category = market.get('specialty', 'general')
            adjusted_confidence = apply_category_multiplier(base_confidence, category)

            # Apply time decay
            end_date = market.get('end_date_iso')
            final_confidence = apply_time_decay(adjusted_confidence, end_date)

            # Update result with adjusted confidence
            confidence_delta = final_confidence - base_confidence
            result['confidence_score'] = round(final_confidence)
            result['base_confidence'] = round(base_confidence)
            result['category_adjustment'] = round(adjusted_confidence - base_confidence, 2)
            result['time_decay_adjustment'] = round(final_confidence - adjusted_confidence, 2)

            # If confidence dropped below threshold, change to SKIP
            if result['decision'] != 'SKIP' and final_confidence < 70:
                result['decision'] = 'SKIP'
                result['reasoning'] += f" [ADJUSTED TO SKIP: confidence dropped from {base_confidence} to {final_confidence} after category/time adjustments]"

            print(f"   🎯 GPT (Orchestrator): decision={result.get('decision')} confidence={result.get('confidence_score')}% (base: {base_confidence}, delta: {confidence_delta:+.1f})")
            return result
    except Exception as e:
        print(f"   ⚠️ Eroare Orchestrator: {e}")

    return {"decision": "SKIP", "confidence_score": 0, "bet_size_percent": 0, "reasoning": "Eroare orchestrator", "estimated_probability": 0.5}

# ============================================
# Functia principala de analiza (cu poly_data)
# ============================================
def analyze_market(market, historical_data=None):
    print(f"\n🔍 Analizez: {market['question'][:60]}...")
    print(f"   Specialitate: {market.get('specialty')} | YES: {market['yes_price']:.2f} | Vol: ${market['volume_24h']:,.0f}")

    # Încarcă date istorice o singură dată dacă nu au fost furnizate
    if historical_data is None:
        historical_data = load_historical_data()
        if historical_data.get("success"):
            print(f"   📊 poly_data: date istorice încărcate")

    print(f"\n   --- Agenti la lucru (6 AI models) ---")

    news_report = run_news_agent(market)
    stats_report = run_stats_agent(market, historical_data)
    memory_report = run_memory_agent(market, historical_data)
    quant_report = run_quant_agent(market, news_report, stats_report, memory_report)  # NEW: Agent 4
    orderbook_report = run_orderbook_agent(market)
    devils_report = run_devils_advocate(market, news_report, stats_report, memory_report)
    decision = run_orchestrator(market, news_report, stats_report, memory_report, quant_report, devils_report, orderbook_report)

    return {
        'market': market,
        'news_report': news_report,
        'stats_report': stats_report,
        'memory_report': memory_report,
        'quant_report': quant_report,  # NEW!
        'orderbook_report': orderbook_report,
        'devils_report': devils_report,
        'decision': decision
    }

if __name__ == "__main__":
    from markets import get_active_markets, filter_by_specialty

    print("🤖 Testam toti agentii AI...\n")
    print("Agenti activi (6 AI models):")
    print(f"   📰 Groq Llama 3.3 70B → Stiri & Sentiment")
    print(f"   📊 GPT-4o mini → Statistici + Chart Analysis")
    print(f"   🧠 {'Claude Haiku' if CLAUDE_ACTIVE else 'GPT-4o mini'} → Memorie & Monte Carlo")
    print(f"   🔢 {'NVIDIA DeepSeek' if NVIDIA_AVAILABLE else 'GPT-4o mini'} → Quant Analysis (NEW)")
    print(f"   😈 Groq Llama 3.3 70B → Avocat Diavol")
    print(f"   🎯 GPT-4o mini → Orchestrator\n")

    # Test parse_json robust
    print("--- Test parse_json robust ---")
    test_cases = [
        '{"key": "value"}',
        '```json\n{"key": "value"}\n```',
        'Iata raspunsul: {"key": "value"} sper ca ajuta',
        '{"key": "value",}',  # trailing comma
    ]
    for tc in test_cases:
        r = parse_json(tc)
        print(f"   Input: {tc[:50]:50s} → Result: {r}")
    print()

    markets = get_active_markets(limit=50)
    filtered = filter_by_specialty(markets)

    if not filtered:
        print("❌ Nu am gasit piete in specialitatile noastre")
    else:
        result = analyze_market(filtered[0])
        decision = result['decision']

        print(f"\n{'='*55}")
        print(f"📊 DECIZIE FINALA")
        print(f"{'='*55}")
        print(f"Piata:      {result['market']['question'][:60]}")
        print(f"Decizie:    {decision['decision']}")
        print(f"Confidence: {decision['confidence_score']}%")
        print(f"Bet size:   {decision['bet_size_percent']}%")
        print(f"Prob est.:  {decision['estimated_probability']:.2f}")
        print(f"Motiv:      {decision['reasoning'][:150]}")
        print(f"{'='*55}")
