"""
Self-Healing Adaptive Web Scraper
Auto-adapts când site-urile își schimbă interfața!

Uses AI (Claude/GPT) to intelligently find data even when CSS selectors break.
"""

import requests
from bs4 import BeautifulSoup
import json
import re
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path
import hashlib


class AdaptiveScraper:
    """
    AI-powered scraper care se auto-repară când site-urile se schimbă.

    Features:
    - Detectează când site-ul s-a schimbat (hash-based)
    - Folosește AI pentru a găsi noi selectori când cei vechi nu funcționează
    - Multiple fallback strategies
    - Învață din eșecuri (salvează lecții)
    """

    def __init__(self, llm_client=None):
        self.llm_client = llm_client  # Claude/GPT for intelligent extraction
        self.cache_dir = Path("scraper_cache")
        self.cache_dir.mkdir(exist_ok=True)
        self.lessons_file = self.cache_dir / "scraper_lessons.json"
        self.lessons = self._load_lessons()

    def _load_lessons(self) -> Dict:
        """Load learned scraping strategies."""
        if self.lessons_file.exists():
            with open(self.lessons_file) as f:
                return json.load(f)
        return {}

    def _save_lesson(self, site: str, strategy: str, success: bool):
        """Save what worked/didn't work."""
        if site not in self.lessons:
            self.lessons[site] = {'strategies': [], 'last_updated': None}

        self.lessons[site]['strategies'].append({
            'strategy': strategy,
            'success': success,
            'timestamp': datetime.now().isoformat()
        })
        self.lessons[site]['last_updated'] = datetime.now().isoformat()

        with open(self.lessons_file, 'w') as f:
            json.dump(self.lessons, f, indent=2)

    def _get_page_hash(self, html: str) -> str:
        """Get hash of page structure (to detect changes)."""
        # Hash based on tag structure, not content
        soup = BeautifulSoup(html, 'html.parser')
        structure = ''.join([tag.name for tag in soup.find_all()])
        return hashlib.md5(structure.encode()).hexdigest()

    def _detect_structure_change(self, site: str, html: str) -> bool:
        """Detect if site structure changed."""
        current_hash = self._get_page_hash(html)
        cache_file = self.cache_dir / f"{site}_hash.txt"

        if cache_file.exists():
            previous_hash = cache_file.read_text().strip()
            if previous_hash != current_hash:
                print(f"   WARNING: {site} structure CHANGED!")
                cache_file.write_text(current_hash)
                return True
        else:
            cache_file.write_text(current_hash)

        return False

    def _strategy_css_selector(self, html: str, selectors: List[str]) -> Optional[List[str]]:
        """Strategy 1: Try known CSS selectors."""
        soup = BeautifulSoup(html, 'html.parser')
        results = []

        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                results.extend([el.get_text(strip=True) for el in elements])

        return results if results else None

    def _strategy_keyword_search(self, html: str, keywords: List[str]) -> Optional[List[str]]:
        """Strategy 2: Search for keywords in text."""
        soup = BeautifulSoup(html, 'html.parser')
        text = soup.get_text()

        results = []
        for keyword in keywords:
            pattern = rf'{keyword}[:\s]+([^\n]+)'
            matches = re.findall(pattern, text, re.IGNORECASE)
            results.extend(matches)

        return results if results else None

    def _strategy_ai_extraction(self, html: str, target: str) -> Optional[List[str]]:
        """Strategy 3: Use AI to intelligently extract data."""
        if not self.llm_client:
            return None

        soup = BeautifulSoup(html, 'html.parser')

        # Clean HTML (remove scripts, styles)
        for tag in soup(['script', 'style', 'nav', 'footer']):
            tag.decompose()

        clean_html = str(soup)[:5000]  # Limit size for LLM

        prompt = f"""Analyze this HTML and extract: {target}

HTML:
{clean_html}

Return ONLY a JSON array of extracted values: ["value1", "value2", ...]
If nothing found, return empty array: []

Response:"""

        try:
            # Try to use LLM client
            if hasattr(self.llm_client, 'generate'):
                response = self.llm_client.generate(prompt, max_tokens=500)
            else:
                # Fallback to OpenAI format
                from openai import OpenAI
                client = OpenAI()
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}]
                ).choices[0].message.content

            # Parse JSON response
            json_match = re.search(r'\[.*?\]', response, re.DOTALL)
            if json_match:
                results = json.loads(json_match.group())
                return results if results else None
        except Exception as e:
            print(f"   WARNING AI extraction failed: {e}")
            return None

    def _strategy_find_by_pattern(self, html: str, pattern: str) -> Optional[List[str]]:
        """Strategy 4: Find by regex pattern."""
        matches = re.findall(pattern, html, re.IGNORECASE | re.DOTALL)
        return matches if matches else None

    def scrape_adaptive(
        self,
        url: str,
        site_name: str,
        target: str,
        css_selectors: List[str] = None,
        keywords: List[str] = None,
        patterns: List[str] = None,
        use_ai: bool = True
    ) -> Dict:
        """
        Adaptive scraping with multiple fallback strategies.

        Args:
            url: URL to scrape
            site_name: Site identifier (for lessons)
            target: What to extract (e.g., "news articles", "prices")
            css_selectors: Known CSS selectors to try
            keywords: Keywords to search for
            patterns: Regex patterns to match
            use_ai: Whether to use AI extraction as fallback

        Returns:
            Dict with success status, data, and strategy used
        """
        print(f"\n   Scraping {site_name}: {url}")

        try:
            # Fetch page
            response = requests.get(url, timeout=15, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            response.raise_for_status()
            html = response.text

            # Detect structure change
            structure_changed = self._detect_structure_change(site_name, html)
            if structure_changed:
                print(f"   INFO: Adapting to new structure...")

            # Try strategies in order (from fastest to slowest)
            strategies = [
                ('css_selector', lambda: self._strategy_css_selector(html, css_selectors) if css_selectors else None),
                ('keyword_search', lambda: self._strategy_keyword_search(html, keywords) if keywords else None),
                ('pattern_match', lambda: self._strategy_find_by_pattern(html, patterns[0]) if patterns else None),
            ]

            # Add AI as last resort (most powerful but slowest)
            if use_ai:
                strategies.append(('ai_extraction', lambda: self._strategy_ai_extraction(html, target)))

            # Try each strategy
            for strategy_name, strategy_func in strategies:
                print(f"   Trying strategy: {strategy_name}...")

                try:
                    results = strategy_func()

                    if results and len(results) > 0:
                        print(f"   OK Strategy '{strategy_name}' succeeded! ({len(results)} items)")
                        self._save_lesson(site_name, strategy_name, success=True)

                        return {
                            'success': True,
                            'data': results,
                            'strategy': strategy_name,
                            'count': len(results),
                            'structure_changed': structure_changed
                        }
                except Exception as e:
                    print(f"   WARNING Strategy '{strategy_name}' failed: {e}")
                    self._save_lesson(site_name, strategy_name, success=False)

            # All strategies failed
            print(f"   ERROR All strategies failed for {site_name}")
            return {
                'success': False,
                'data': [],
                'strategy': None,
                'error': 'All strategies failed'
            }

        except Exception as e:
            print(f"   ERROR Scraping failed: {e}")
            return {
                'success': False,
                'data': [],
                'strategy': None,
                'error': str(e)
            }

    def get_best_strategy(self, site: str) -> Optional[str]:
        """Get best working strategy for a site (from lessons)."""
        if site not in self.lessons:
            return None

        strategies = self.lessons[site]['strategies']
        successful = [s for s in strategies if s['success']]

        if successful:
            # Return most recent successful strategy
            return successful[-1]['strategy']

        return None


# ============================================
# INTEGRATION HELPERS
# ============================================

def create_adaptive_scrapers() -> Dict[str, Dict]:
    """
    Create adaptive scraper configs for all sites.
    """
    return {
        'bbc_news': {
            'url': 'https://www.bbc.com/news',
            'target': 'news article titles',
            'css_selectors': ['.gs-c-promo-heading__title', 'h3.gs-c-promo-heading'],
            'keywords': ['headline', 'breaking', 'news'],
            'patterns': [r'<h[23][^>]*>([^<]+)</h[23]>']
        },
        'worldmonitor': {
            'url': 'https://worldmonitor.app',
            'target': 'geopolitical events',
            'css_selectors': ['.event-title', '.conflict-name'],
            'keywords': ['conflict', 'war', 'tension', 'crisis'],
            'patterns': [r'(?:conflict|war|crisis):\s*([^\n]+)']
        },
        'reddit_polymarket': {
            'url': 'https://old.reddit.com/r/polymarket',
            'target': 'post titles',
            'css_selectors': ['.title', 'a.title'],
            'keywords': ['bet', 'market', 'prediction'],
            'patterns': [r'<a[^>]*class="title"[^>]*>([^<]+)</a>']
        },
        'twitter_nitter': {
            'url': 'https://nitter.net/search?q=polymarket',
            'target': 'tweet content',
            'css_selectors': ['.tweet-content', '.tweet-text'],
            'keywords': ['polymarket', 'prediction'],
            'patterns': [r'<div[^>]*class="tweet-content"[^>]*>([^<]+)</div>']
        }
    }


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing Adaptive Scraper...\n")

    # Initialize with AI fallback
    try:
        from openai import OpenAI
        llm_client = OpenAI()
        print("OK LLM client available for AI extraction\n")
    except:
        llm_client = None
        print("WARNING LLM not available - AI extraction disabled\n")

    scraper = AdaptiveScraper(llm_client=llm_client)

    # Test on BBC News
    configs = create_adaptive_scrapers()
    config = configs['bbc_news']

    result = scraper.scrape_adaptive(
        url=config['url'],
        site_name='bbc_news',
        target=config['target'],
        css_selectors=config['css_selectors'],
        keywords=config['keywords'],
        patterns=config['patterns'],
        use_ai=True
    )

    print("\n" + "="*70)
    print("SCRAPING RESULT")
    print("="*70)
    print(f"Success: {result['success']}")
    print(f"Strategy used: {result.get('strategy')}")
    print(f"Items found: {result.get('count', 0)}")
    print(f"Structure changed: {result.get('structure_changed', False)}")

    if result['data']:
        print(f"\nSample data (first 3):")
        for i, item in enumerate(result['data'][:3], 1):
            print(f"  {i}. {item[:100]}...")

    print("\nOK Adaptive Scraper test complete!")
