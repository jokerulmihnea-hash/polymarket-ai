import requests
import feedparser
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")

# RSS Feeds gratuite - fara API key
RSS_FEEDS = {
    'general': [
        'https://feeds.bbci.co.uk/news/rss.xml',
        'https://rss.reuters.com/reuters/topNews',
    ],
    'politics': [
        'https://feeds.bbci.co.uk/news/politics/rss.xml',
        'https://rss.politico.com/politics-news.xml',
    ],
    'crypto': [
        'https://messari.io/rss',
        'https://cointelegraph.com/rss',
        'https://coindesk.com/arc/outboundfeeds/rss/',
    ],
    'sports': [
        'https://feeds.bbci.co.uk/sport/rss.xml',
    ]
}

def get_rss_news(topic=None, max_articles=10):
    articles = []
    feeds = RSS_FEEDS.get(topic, RSS_FEEDS['general'])
    
    for feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:5]:
                articles.append({
                    'title': entry.get('title', ''),
                    'summary': entry.get('summary', '')[:300],
                    'published': entry.get('published', ''),
                    'source': 'RSS'
                })
        except Exception as e:
            print(f"⚠️ Eroare RSS {feed_url}: {e}")
    
    return articles[:max_articles]

def get_newsapi(query, max_articles=10):
    if not NEWSAPI_KEY:
        print("⚠️ NewsAPI key lipsa")
        return []
    
    try:
        url = "https://newsapi.org/v2/everything"
        params = {
            'q': query,
            'language': 'en',
            'sortBy': 'publishedAt',
            'pageSize': max_articles,
            'apiKey': NEWSAPI_KEY
        }
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        articles = []
        for article in data.get('articles', []):
            articles.append({
                'title': article.get('title', ''),
                'summary': article.get('description', '')[:300],
                'published': article.get('publishedAt', ''),
                'source': 'NewsAPI'
            })
        return articles
    except Exception as e:
        print(f"⚠️ Eroare NewsAPI: {e}")
        return []

def get_coingecko_news():
    try:
        url = "https://api.coingecko.com/api/v3/news"
        response = requests.get(url, timeout=10)
        data = response.json()
        
        articles = []
        for item in data.get('data', [])[:10]:
            articles.append({
                'title': item.get('title', ''),
                'summary': item.get('description', '')[:300],
                'published': item.get('updated_at', ''),
                'source': 'CoinGecko'
            })
        return articles
    except Exception as e:
        print(f"⚠️ Eroare CoinGecko: {e}")
        return []

def get_gdelt_news(query, max_articles=10):
    try:
        url = "https://api.gdeltproject.org/api/v2/doc/doc"
        params = {
            'query': query,
            'mode': 'artlist',
            'maxrecords': max_articles,
            'format': 'json'
        }
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()

        # Check content type before parsing
        content_type = response.headers.get('Content-Type', '')
        if 'application/json' not in content_type and 'text/json' not in content_type:
            print(f"⚠️ GDELT returned non-JSON content: {content_type}")
            return []

        # Check if response is empty
        if not response.text or response.text.strip() == '':
            print(f"⚠️ GDELT returned empty response")
            return []

        data = response.json()

        articles = []
        for item in data.get('articles', []):
            articles.append({
                'title': item.get('title', ''),
                'summary': '',
                'published': item.get('seendate', ''),
                'source': 'GDELT'
            })
        return articles
    except (requests.exceptions.JSONDecodeError, ValueError) as e:
        print(f"⚠️ GDELT JSON parse error: {e} (service may be down)")
        return []
    except requests.exceptions.RequestException as e:
        print(f"⚠️ GDELT network error: {e}")
        return []
    except Exception as e:
        print(f"⚠️ GDELT unexpected error: {e}")
        return []

def get_all_news(topic, query):
    print(f"📰 Colectez stiri despre: {query}")
    
    all_articles = []
    
    # RSS feeds
    rss = get_rss_news(topic=topic, max_articles=5)
    all_articles.extend(rss)
    print(f"   RSS: {len(rss)} articole")
    
    # NewsAPI
    newsapi = get_newsapi(query=query, max_articles=5)
    all_articles.extend(newsapi)
    print(f"   NewsAPI: {len(newsapi)} articole")
    
    # GDELT
    gdelt = get_gdelt_news(query=query, max_articles=5)
    all_articles.extend(gdelt)
    print(f"   GDELT: {len(gdelt)} articole")
    
    # CoinGecko doar pentru crypto
    if topic == 'crypto':
        crypto = get_coingecko_news()
        all_articles.extend(crypto)
        print(f"   CoinGecko: {len(crypto)} articole")

    # Manifold Markets - CROSS-PLATFORM INTELLIGENCE (100k+ markets!)
    try:
        from manifold_markets import ManifoldMarketsAPI
        manifold = ManifoldMarketsAPI()
        manifold_intel = manifold.get_cross_platform_intelligence(query)
        if manifold_intel.get('success'):
            print(f"   Manifold: {manifold_intel['similar_markets']} similar markets")
            # Add as article for context
            all_articles.append({
                'title': 'Cross-Platform Intelligence (Manifold Markets)',
                'summary': manifold_intel['intelligence'],
                'published': datetime.now().isoformat(),
                'source': 'Manifold Markets'
            })
    except Exception as e:
        print(f"   WARNING Manifold unavailable: {e}")

    print(f"   Total: {len(all_articles)} articole\n")
    return all_articles

def format_news_for_ai(articles):
    if not articles:
        return "Nu am gasit stiri relevante."
    
    formatted = ""
    for i, article in enumerate(articles, 1):
        formatted += f"\n{i}. [{article['source']}] {article['title']}"
        if article['summary']:
            formatted += f"\n   {article['summary']}"
        formatted += "\n"
    
    return formatted

if __name__ == "__main__":
    print("🔍 Testam toate sursele de stiri...\n")
    
    # Test general
    articles = get_all_news(topic='politics', query='US elections')
    print(format_news_for_ai(articles[:3]))
    
    # Test crypto
    articles = get_all_news(topic='crypto', query='Bitcoin')
    print(format_news_for_ai(articles[:3]))
    
    print("✅ Testare completa!")