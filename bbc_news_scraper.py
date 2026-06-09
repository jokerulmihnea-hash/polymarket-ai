"""
BBC News Intelligence Scraper

Scrapes breaking news, live updates, and analysis from bbc.com for:
- Politics and government
- Business and economy
- Science and technology
- World conflicts
- Any market-relevant topics

Usage:
    from bbc_news_scraper import BBCNewsScraper
    bbc = BBCNewsScraper()
    news = bbc.get_relevant_news("Will Bitcoin reach $100k?")
"""

import requests
from typing import Dict, List, Optional
import re
from datetime import datetime


class BBCNewsScraper:
    """
    Scrape real-time news intelligence from BBC.
    """

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.base_url = "https://www.bbc.com"

    def get_relevant_news(self, market_question: str) -> Dict:
        """
        Extrage tiri BBC relevante pentru o pia.

        Args:
            market_question: Market question text

        Returns:
            Dict cu news data
        """
        print(f"\n BBC News Intelligence")
        print("-" * 70)

        # Extract keywords
        keywords = self._extract_keywords(market_question)

        if not keywords:
            print(" No clear keywords detected")
            return {
                'relevant': False,
                'keywords': [],
                'articles': []
            }

        print(f" Searching for: {', '.join(keywords)}")

        # Scrape BBC sections
        articles = []

        # Try BBC Search
        search_articles = self._search_bbc(keywords)
        articles.extend(search_articles)

        # Try category-specific pages
        category_articles = self._scrape_by_category(keywords, market_question)
        articles.extend(category_articles)

        # Deduplicate
        articles = self._deduplicate_articles(articles)

        # Generate summary
        summary = self._generate_news_summary(articles, keywords)

        result = {
            'relevant': len(articles) > 0,
            'keywords': keywords,
            'articles': articles[:10],  # Top 10
            'summary': summary,
            'timestamp': datetime.now().isoformat()
        }

        print(f" Found {len(articles)} relevant BBC articles")
        if articles:
            print(f" Top article: {articles[0]['title'][:60]}...")

        return result

    def _extract_keywords(self, question: str) -> List[str]:
        """Extract searchable keywords from market question."""
        question_lower = question.lower()

        # Remove common words
        stop_words = {'will', 'the', 'be', 'in', 'on', 'at', 'to', 'of', 'a', 'by', 'before', 'after'}

        # Split and clean
        words = re.findall(r'\b\w+\b', question_lower)
        keywords = [w for w in words if w not in stop_words and len(w) > 3]

        # Prioritize named entities (capitalized words in original)
        capitalized = re.findall(r'\b[A-Z][a-z]+\b', question)

        # Combine
        all_keywords = list(set(capitalized + keywords))

        return all_keywords[:5]  # Top 5 keywords

    def _search_bbc(self, keywords: List[str]) -> List[Dict]:
        """
        Search BBC for keywords.

        Note: BBC search is at /search?q=query
        """
        articles = []

        try:
            # Try first keyword as main search
            search_query = keywords[0] if keywords else "news"
            url = f"{self.base_url}/search?q={search_query}"

            response = self.session.get(url, timeout=15)
            response.raise_for_status()

            # Parse search results
            # BBC search results are in <article> tags with class "ssrcss-*"
            text = response.text

            # Extract headlines (look for patterns like "h3" or "headline")
            headline_pattern = r'<h[23][^>]*>([^<]+)</h[23]>'
            headlines = re.findall(headline_pattern, text, re.IGNORECASE)

            # Extract links
            link_pattern = r'href="(/news/[^"]+)"'
            links = re.findall(link_pattern, text)

            # Combine headlines with links
            for i, headline in enumerate(headlines[:5]):  # Top 5
                article = {
                    'title': headline.strip(),
                    'url': f"{self.base_url}{links[i]}" if i < len(links) else url,
                    'source': 'BBC Search',
                    'relevance': 'high' if any(k in headline.lower() for k in keywords) else 'medium'
                }
                articles.append(article)

        except Exception as e:
            print(f" BBC search error: {e}")

        return articles

    def _scrape_by_category(self, keywords: List[str], question: str) -> List[Dict]:
        """
        Scrape category-specific BBC pages.
        """
        articles = []

        # Determine relevant categories
        categories = self._determine_categories(question)

        for category in categories:
            try:
                url = f"{self.base_url}/{category}"

                response = self.session.get(url, timeout=15)
                response.raise_for_status()
                text = response.text

                # Extract headlines from category page
                headline_pattern = r'<h[23][^>]*>([^<]+)</h[23]>'
                headlines = re.findall(headline_pattern, text, re.IGNORECASE)

                # Filter by keyword relevance
                for headline in headlines[:10]:
                    if any(keyword.lower() in headline.lower() for keyword in keywords):
                        article = {
                            'title': headline.strip(),
                            'url': url,
                            'source': f'BBC {category.capitalize()}',
                            'relevance': 'medium'
                        }
                        articles.append(article)

            except Exception as e:
                print(f" BBC {category} scrape error: {e}")

        return articles

    def _determine_categories(self, question: str) -> List[str]:
        """Determine relevant BBC categories based on question."""
        question_lower = question.lower()

        categories = []

        # Politics
        if any(word in question_lower for word in ['election', 'president', 'government', 'politics', 'vote', 'congress', 'parliament']):
            categories.append('news/politics')

        # Business/Economy
        if any(word in question_lower for word in ['economy', 'market', 'stock', 'trade', 'gdp', 'inflation', 'bitcoin', 'crypto', 'price', 'dollar']):
            categories.append('news/business')

        # Technology
        if any(word in question_lower for word in ['tech', 'technology', 'ai', 'artificial intelligence', 'software', 'apple', 'google', 'meta', 'amazon']):
            categories.append('news/technology')

        # World/International
        if any(word in question_lower for word in ['war', 'conflict', 'russia', 'ukraine', 'china', 'iran', 'israel', 'invasion', 'attack']):
            categories.append('news/world')

        # Science
        if any(word in question_lower for word in ['climate', 'weather', 'space', 'nasa', 'vaccine', 'covid', 'pandemic', 'science']):
            categories.append('news/science-environment')

        # Default to general news if no specific category
        if not categories:
            categories.append('news')

        return categories

    def _deduplicate_articles(self, articles: List[Dict]) -> List[Dict]:
        """Remove duplicate articles by title."""
        seen_titles = set()
        unique_articles = []

        for article in articles:
            title_lower = article['title'].lower()
            if title_lower not in seen_titles:
                seen_titles.add(title_lower)
                unique_articles.append(article)

        return unique_articles

    def _generate_news_summary(self, articles: List[Dict], keywords: List[str]) -> str:
        """Generate summary of news intelligence."""
        if not articles:
            return f"No recent BBC coverage found for {', '.join(keywords)}"

        summary = f"BBC has {len(articles)} articles covering {', '.join(keywords)}. "

        # Count by relevance
        high_rel = sum(1 for a in articles if a.get('relevance') == 'high')
        if high_rel > 0:
            summary += f"{high_rel} highly relevant. "

        # Mention top article
        if articles:
            summary += f"Latest: {articles[0]['title'][:80]}..."

        return summary


# ============================================
# INTEGRATION HELPER
# ============================================

def integrate_bbc_with_agents(market: Dict, bbc: BBCNewsScraper) -> str:
    """
    Integreaz BBC news n agent prompt context.

    Args:
        market: Market data dict
        bbc: BBCNewsScraper instance

    Returns:
        Context string for agent prompts
    """
    news = bbc.get_relevant_news(market['question'])

    if not news['relevant']:
        return ""

    # Build context string
    context = f"\n BBC NEWS INTELLIGENCE:\n"
    context += f"Keywords: {', '.join(news['keywords'])}\n"
    context += f"Summary: {news['summary']}\n\n"

    # Add top 5 articles
    context += "Top BBC Articles:\n"
    for i, article in enumerate(news['articles'][:5], 1):
        context += f"   {i}. {article['title']}\n"
        context += f"      Source: {article['source']} | Relevance: {article['relevance']}\n"

    context += "\n"

    return context


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing BBC News Scraper...\n")

    bbc = BBCNewsScraper()

    # Test markets
    test_markets = [
        {'question': 'Will Bitcoin reach $100,000 by 2026?'},
        {'question': 'Will Trump win the 2024 election?'},
        {'question': 'Will Russia invade Ukraine again?'},
        {'question': 'Will inflation reach 5% in 2026?'}
    ]

    for market in test_markets:
        print(f"\n{'='*70}")
        print(f"Testing: {market['question']}")
        print('='*70)

        result = bbc.get_relevant_news(market['question'])

        if result['relevant']:
            print(f"\n News Summary:")
            print(f"   Keywords: {', '.join(result['keywords'])}")
            print(f"   Articles: {len(result['articles'])}")
            print(f"   Summary: {result['summary']}")

            if result['articles']:
                print(f"\n   Top 3 Headlines:")
                for i, article in enumerate(result['articles'][:3], 1):
                    print(f"      {i}. {article['title']}")
        else:
            print(f"\n No relevant BBC coverage found")

    print("\n BBC News Scraper tests complete!")
