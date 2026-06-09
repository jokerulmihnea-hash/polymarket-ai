#!/usr/bin/env python3
"""
Copy only essential files from polymarket-ai to polymarket-ai-github
Excludes: temp files, test scripts, large data, caches, etc.
"""

import os
import shutil
from pathlib import Path

SOURCE = Path("../polymarket-ai")
DEST = Path(".")

# Essential Python modules (production code)
ESSENTIAL_PY_FILES = [
    "main.py",
    "agents.py",
    "agents_ruflo.py",
    "trader.py",
    "memory.py",
    "markets.py",
    "news.py",
    "reflection.py",
    "autotuning.py",
    "historical.py",
    "obsidian_brain.py",
    "kelly_criterion.py",
    "correlation_detector.py",
    "statistical_arbitrage.py",
    "crypto_chart_analyzer.py",
    "orderbook_analysis.py",
    "pattern_mining.py",
    "backtest.py",
    "monitor_system.py",
    "polymarket_official_api.py",
    "polymarketdata_api.py",
    "websocket_feeds.py",
    "quant_agent.py",
    "bedrock_agent.py",
    "debate_system.py",
    "nvidia_api.py",
    "bbc_news_scraper.py",
    "worldmonitor_intelligence.py",
    "intelligence_suite.py",
    "adaptive_scraper.py",
    "explainability.py",
    "copy_trading.py",
    "manifold_markets.py",
    "risk_analytics.py",
    "performance_tuner.py",
    "system_status.py",
    "smart_money_scraper.py",
    "kronos_integration.py",
    "full_automation.py",
    "claude_with_bedrock_fallback.py",
]

# Essential documentation
ESSENTIAL_DOCS = [
    "README.md",
    "CLAUDE.md",
    "LICENSE",
    "requirements.txt",
    ".gitignore",
    ".env.example",
    "DEPLOYMENT_CHECKLIST.txt",
    "KELLY_CRITERION_README.md",
    "CORRELATION_README.md",
    "LEARNING_SYSTEM.md",
    "MONITORING_GUIDE.md",
    "QUICK_START.md",
    "EXTERNAL_INTELLIGENCE_README.md",
    "INTELLIGENCE_SUITE_README.md",
]

# Essential folders (with structure)
ESSENTIAL_FOLDERS = [
    ".claude-flow/",
    "poly_data_sync/",
    "docs/",
]

# Small config files
SMALL_CONFIGS = [
    "settings.json",
    "pattern_mining_model.json",
]

def copy_file(src, dst):
    """Copy a single file, creating parent dirs if needed"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.exists():
        shutil.copy2(src, dst)
        print(f"[OK] {dst}")
        return True
    else:
        print(f"[SKIP] Missing: {src}")
        return False

def copy_folder_structure(src_folder, dst_folder, exclude_patterns=None):
    """Copy folder structure excluding specified patterns"""
    if exclude_patterns is None:
        exclude_patterns = ['__pycache__', '*.pyc', '*.log', '*.db',
                           'data/', 'logs/', 'sessions/']

    if not src_folder.exists():
        print(f"[SKIP] Folder not found: {src_folder}")
        return

    for item in src_folder.rglob('*'):
        # Skip excluded patterns
        if any(pattern in str(item) for pattern in exclude_patterns):
            continue

        relative = item.relative_to(src_folder)
        dest_item = dst_folder / relative

        if item.is_file():
            dest_item.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dest_item)
            print(f"[OK] {dest_item}")

def main():
    print("Creating clean GitHub-ready copy...\n")

    copied = 0

    # Copy essential Python files
    print("\n[*] Copying Python modules...")
    for py_file in ESSENTIAL_PY_FILES:
        if copy_file(SOURCE / py_file, DEST / py_file):
            copied += 1

    # Copy documentation
    print("\n[*] Copying documentation...")
    for doc in ESSENTIAL_DOCS:
        if copy_file(SOURCE / doc, DEST / doc):
            copied += 1

    # Copy config files
    print("\n[*] Copying configs...")
    for cfg in SMALL_CONFIGS:
        if copy_file(SOURCE / cfg, DEST / cfg):
            copied += 1

    # Copy folder structures
    print("\n[*] Copying folder structures...")
    for folder in ESSENTIAL_FOLDERS:
        src_folder = SOURCE / folder
        dst_folder = DEST / folder
        copy_folder_structure(src_folder, dst_folder)

    # Create empty placeholder folders
    print("\n[*] Creating placeholder folders...")
    placeholders = [
        "backtest_reports/.gitkeep",
        "charts_temp/.gitkeep",
        "scraper_cache/.gitkeep",
        "poly_data_sync/processed/.gitkeep",
        "polymarket_historical_data/.gitkeep",
    ]
    for placeholder in placeholders:
        p = DEST / placeholder
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# Placeholder - this folder is generated at runtime\n")
        print(f"[OK] {p}")

    print(f"\n[OK] Done! Copied {copied} essential files.")
    print(f"[*] Clean repo at: {DEST.absolute()}")
    print("\n[*] Next steps:")
    print("1. cd ../polymarket-ai-github")
    print("2. git init")
    print("3. git add .")
    print("4. git commit -m 'Initial commit'")
    print("5. Review files before pushing to GitHub!")

if __name__ == "__main__":
    main()
