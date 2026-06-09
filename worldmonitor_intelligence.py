"""
World Monitor Intelligence Integration

Scrapes geopolitical intelligence from worldmonitor.app for:
- Military conflicts and movements
- Political tensions and sanctions
- Economic disruptions
- Infrastructure outages
- Natural disasters
- Nuclear/military base activity

Usage:
    from worldmonitor_intelligence import WorldMonitorIntel
    intel = WorldMonitorIntel()
    data = intel.get_geopolitical_context("Will Iran attack Israel in 2026?")
"""

import requests
from typing import Dict, List, Optional
import re
from datetime import datetime


class WorldMonitorIntel:
    """
    Scrape geopolitical intelligence from World Monitor dashboard.
    """

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.base_url = "https://www.worldmonitor.app"

    def get_geopolitical_context(self, market_question: str) -> Dict:
        """
        Extrage context geopolitic relevant pentru o pia.

        Args:
            market_question: Market question text

        Returns:
            Dict cu intelligence data
        """
        print(f"\n World Monitor Intelligence")
        print("-" * 70)

        # Detect relevant keywords
        keywords = self._extract_geopolitical_keywords(market_question)

        if not keywords:
            print(" No geopolitical keywords detected, skipping")
            return {
                'relevant': False,
                'keywords': [],
                'intelligence': {}
            }

        print(f" Detected keywords: {', '.join(keywords)}")

        # Scrape relevant layers
        intelligence = {}

        if self._is_conflict_related(keywords):
            intelligence['conflicts'] = self._get_conflict_data(keywords)

        if self._is_military_related(keywords):
            intelligence['military'] = self._get_military_data(keywords)

        if self._is_economic_related(keywords):
            intelligence['economic'] = self._get_economic_data(keywords)

        if self._is_infrastructure_related(keywords):
            intelligence['infrastructure'] = self._get_infrastructure_data(keywords)

        # Generate summary
        summary = self._generate_summary(intelligence, keywords)

        result = {
            'relevant': True,
            'keywords': keywords,
            'intelligence': intelligence,
            'summary': summary,
            'timestamp': datetime.now().isoformat()
        }

        print(f" Extracted {len(intelligence)} intelligence categories")
        print(f" Summary: {summary[:100]}...")

        return result

    def _extract_geopolitical_keywords(self, question: str) -> List[str]:
        """Extract geopolitical keywords from market question."""
        question_lower = question.lower()

        keyword_map = {
            # Countries
            'iran', 'israel', 'russia', 'ukraine', 'china', 'taiwan', 'north korea',
            'south korea', 'syria', 'yemen', 'gaza', 'palestine', 'lebanon',
            # Conflict terms
            'war', 'attack', 'invasion', 'strike', 'conflict', 'military', 'troops',
            'missile', 'nuclear', 'sanctions', 'embargo', 'blockade',
            # Political
            'coup', 'regime', 'revolution', 'protest', 'election', 'government',
            # Economic
            'oil', 'gas', 'energy', 'trade', 'exports', 'imports', 'economy',
            # Infrastructure
            'power', 'outage', 'blackout', 'infrastructure', 'pipeline', 'refinery'
        }

        found_keywords = []
        for keyword in keyword_map:
            if keyword in question_lower:
                found_keywords.append(keyword)

        return found_keywords

    def _is_conflict_related(self, keywords: List[str]) -> bool:
        """Check if keywords indicate conflict/war context."""
        conflict_terms = {'war', 'attack', 'invasion', 'strike', 'conflict', 'missile', 'troops'}
        return bool(set(keywords) & conflict_terms)

    def _is_military_related(self, keywords: List[str]) -> bool:
        """Check if keywords indicate military activity."""
        military_terms = {'military', 'troops', 'base', 'nuclear', 'missile', 'strike'}
        return bool(set(keywords) & military_terms)

    def _is_economic_related(self, keywords: List[str]) -> bool:
        """Check if keywords indicate economic context."""
        economic_terms = {'oil', 'gas', 'energy', 'trade', 'sanctions', 'embargo', 'economy'}
        return bool(set(keywords) & economic_terms)

    def _is_infrastructure_related(self, keywords: List[str]) -> bool:
        """Check if keywords indicate infrastructure."""
        infra_terms = {'power', 'outage', 'blackout', 'infrastructure', 'pipeline', 'refinery'}
        return bool(set(keywords) & infra_terms)

    def _get_conflict_data(self, keywords: List[str]) -> Dict:
        """
        Scrape conflict/hotspot data from World Monitor.

        Note: Since World Monitor is a dynamic dashboard, we'll scrape
        the main page and parse conflict-related content.
        """
        try:
            # Build URL with conflict layers
            url = f"{self.base_url}/?view=global&timeRange=7d&layers=conflicts,hotspots,iranAttacks"

            response = self.session.get(url, timeout=15)
            response.raise_for_status()

            # Extract text content
            text = response.text

            # Search for conflict mentions
            conflict_mentions = []
            for keyword in keywords:
                if keyword in text.lower():
                    # Extract context around keyword (50 chars before/after)
                    pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    conflict_mentions.extend(matches[:3])  # Max 3 mentions per keyword

            return {
                'active': len(conflict_mentions) > 0,
                'mentions': conflict_mentions[:5],  # Top 5 mentions
                'source': 'World Monitor - Conflicts Layer',
                'layer_url': url
            }

        except Exception as e:
            print(f" Conflict data scrape error: {e}")
            return {
                'active': False,
                'mentions': [],
                'error': str(e)
            }

    def _get_military_data(self, keywords: List[str]) -> Dict:
        """Scrape military activity data."""
        try:
            url = f"{self.base_url}/?view=global&timeRange=7d&layers=military,bases,nuclear"

            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            text = response.text

            # Search for military mentions
            military_mentions = []
            for keyword in keywords:
                if keyword in text.lower():
                    pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    military_mentions.extend(matches[:3])

            return {
                'activity_detected': len(military_mentions) > 0,
                'mentions': military_mentions[:5],
                'source': 'World Monitor - Military Layer',
                'layer_url': url
            }

        except Exception as e:
            print(f" Military data scrape error: {e}")
            return {
                'activity_detected': False,
                'mentions': [],
                'error': str(e)
            }

    def _get_economic_data(self, keywords: List[str]) -> Dict:
        """Scrape economic/sanctions data."""
        try:
            url = f"{self.base_url}/?view=global&timeRange=7d&layers=economic,sanctions"

            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            text = response.text

            # Search for economic mentions
            economic_mentions = []
            for keyword in keywords:
                if keyword in text.lower():
                    pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    economic_mentions.extend(matches[:3])

            return {
                'disruptions_detected': len(economic_mentions) > 0,
                'mentions': economic_mentions[:5],
                'source': 'World Monitor - Economic Layer',
                'layer_url': url
            }

        except Exception as e:
            print(f" Economic data scrape error: {e}")
            return {
                'disruptions_detected': False,
                'mentions': [],
                'error': str(e)
            }

    def _get_infrastructure_data(self, keywords: List[str]) -> Dict:
        """Scrape infrastructure/outages data."""
        try:
            url = f"{self.base_url}/?view=global&timeRange=7d&layers=outages,waterways"

            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            text = response.text

            # Search for infrastructure mentions
            infra_mentions = []
            for keyword in keywords:
                if keyword in text.lower():
                    pattern = rf'.{{0,50}}{re.escape(keyword)}.{{0,50}}'
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    infra_mentions.extend(matches[:3])

            return {
                'outages_detected': len(infra_mentions) > 0,
                'mentions': infra_mentions[:5],
                'source': 'World Monitor - Infrastructure Layer',
                'layer_url': url
            }

        except Exception as e:
            print(f" Infrastructure data scrape error: {e}")
            return {
                'outages_detected': False,
                'mentions': [],
                'error': str(e)
            }

    def _generate_summary(self, intelligence: Dict, keywords: List[str]) -> str:
        """Generate human-readable summary of intelligence."""
        summary_parts = []

        if 'conflicts' in intelligence and intelligence['conflicts'].get('active'):
            summary_parts.append(f"Active conflicts detected involving {', '.join(keywords)}")

        if 'military' in intelligence and intelligence['military'].get('activity_detected'):
            summary_parts.append("Military activity detected in region")

        if 'economic' in intelligence and intelligence['economic'].get('disruptions_detected'):
            summary_parts.append("Economic disruptions or sanctions detected")

        if 'infrastructure' in intelligence and intelligence['infrastructure'].get('outages_detected'):
            summary_parts.append("Infrastructure issues detected")

        if not summary_parts:
            summary_parts.append("No significant geopolitical activity detected")

        return ". ".join(summary_parts)


# ============================================
# INTEGRATION WITH INTELLIGENCE SUITE
# ============================================

def integrate_worldmonitor_with_agents(market: Dict, worldmonitor: WorldMonitorIntel) -> str:
    """
    Integreaz World Monitor intelligence n agent prompt context.

    Args:
        market: Market data dict
        worldmonitor: WorldMonitorIntel instance

    Returns:
        Context string for agent prompts
    """
    intel = worldmonitor.get_geopolitical_context(market['question'])

    if not intel['relevant']:
        return ""

    # Build context string
    context = f"\n WORLD MONITOR GEOPOLITICAL INTELLIGENCE:\n"
    context += f"Keywords: {', '.join(intel['keywords'])}\n"
    context += f"Summary: {intel['summary']}\n\n"

    # Add category details
    for category, data in intel['intelligence'].items():
        context += f" {category.upper()}:\n"

        # Extract mentions
        mentions = data.get('mentions', [])
        if mentions:
            context += f"   - {len(mentions)} relevant mentions detected\n"
            context += f"   - Sample: {mentions[0][:100]}...\n"
        else:
            context += f"   - No significant activity\n"

        context += "\n"

    return context


# ============================================
# TEST
# ============================================

if __name__ == "__main__":
    print("Testing World Monitor Intelligence...\n")

    intel = WorldMonitorIntel()

    # Test markets
    test_markets = [
        {'question': 'Will Iran attack Israel in 2026?'},
        {'question': 'Will Russia invade Ukraine again in 2026?'},
        {'question': 'Will oil prices reach $150 in 2026?'},
        {'question': 'Will Bitcoin reach $100k?'}  # Non-geopolitical
    ]

    for market in test_markets:
        print(f"\n{'='*70}")
        print(f"Testing: {market['question']}")
        print('='*70)

        result = intel.get_geopolitical_context(market['question'])

        if result['relevant']:
            print(f"\n Intelligence Summary:")
            print(f"   Keywords: {', '.join(result['keywords'])}")
            print(f"   Categories: {', '.join(result['intelligence'].keys())}")
            print(f"   Summary: {result['summary']}")
        else:
            print(f"\n Not geopolitically relevant")

    print("\n World Monitor Intelligence tests complete!")
