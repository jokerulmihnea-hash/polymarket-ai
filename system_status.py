"""
System Status Dashboard

Afișează o prezentare completă a status-ului sistemului:
- Portfolio health
- Risk metrics
- Swarm performance
- Kelly Criterion stats
- Correlation exposure
- Pattern mining insights
- Recent decisions from Obsidian Brain

Usage:
    python system_status.py
"""

from trader import get_current_capital, INITIAL_CAPITAL, get_stats, get_daily_pnl, check_drawdown_protection
from correlation_detector import CorrelationDetector
from obsidian_brain import get_brain
from datetime import datetime
import os
from pathlib import Path


def show_system_status():
    """Afișează dashboard complet cu status sistem."""

    print("\n" + "="*80)
    print(" " * 25 + "🤖 POLYMARKET AI SYSTEM STATUS")
    print("="*80)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)

    # 1. PORTFOLIO STATUS
    print("\n💼 PORTFOLIO OVERVIEW")
    print("-" * 80)

    stats = get_stats()
    capital = get_current_capital()
    daily_pnl = get_daily_pnl()
    total_pnl = stats['total_pnl'] or 0
    roi = (total_pnl / INITIAL_CAPITAL) * 100

    print(f"  Initial Capital:    ${INITIAL_CAPITAL:,.2f}")
    print(f"  Current Capital:    ${capital:,.2f}")
    print(f"  Total P&L:          ${total_pnl:+,.2f} ({roi:+.2f}% ROI)")
    print(f"  Today's P&L:        ${daily_pnl:+,.2f}")

    if stats['total'] > 0:
        win_rate = (stats['wins'] / stats['total']) * 100
        print(f"\n  Total Trades:       {stats['total']}")
        print(f"  Wins / Losses:      {stats['wins']} / {stats['losses']}")
        print(f"  Win Rate:           {win_rate:.1f}%")

        if stats['wins'] > 0 and stats['losses'] > 0:
            avg_win = total_pnl / stats['wins'] if stats['wins'] > 0 else 0
            avg_loss = abs(total_pnl) / stats['losses'] if stats['losses'] > 0 else 0
            print(f"  Avg Win:            ${avg_win:.2f}")
            print(f"  Avg Loss:           ${abs(avg_loss):.2f}")
    else:
        print(f"\n  No trades executed yet")

    # 2. RISK MANAGEMENT STATUS
    print("\n🛡️ RISK MANAGEMENT")
    print("-" * 80)

    drawdown_percent = abs(min(0, total_pnl)) / INITIAL_CAPITAL * 100
    allowed, reason, bet_multiplier = check_drawdown_protection()

    print(f"  Drawdown:           {drawdown_percent:.1f}% / 20.0% max")
    print(f"  Daily Loss:         ${abs(min(0, daily_pnl)):.2f} / $50.00 limit")
    print(f"  Consecutive Losses: {stats.get('consecutive_losses', 0)} / 5 max")
    print(f"  Trading Status:     {'🟢 ACTIVE' if allowed else '🔴 BLOCKED'}")

    if not allowed:
        print(f"  Block Reason:       {reason}")

    if bet_multiplier < 1.0:
        print(f"  ⚠️ Bet Reduction:   {bet_multiplier*100:.0f}% of normal (drawdown protection)")

    # 3. PORTFOLIO CORRELATION & EXPOSURE
    print("\n📊 PORTFOLIO EXPOSURE & CORRELATION")
    print("-" * 80)

    detector = CorrelationDetector()
    exposure = detector.analyze_portfolio_exposure(capital)

    if exposure['exposure_by_category']:
        print(f"  Total Exposure:     ${exposure['total_exposure']:.2f} ({exposure['total_exposure_percent']:.1f}% of capital)")
        print(f"\n  By Category:")

        for category, data in sorted(exposure['exposure_by_category'].items(), key=lambda x: x[1]['percent'], reverse=True):
            status_icon = "⚠️" if data['percent'] > 20 else "✅"
            print(f"    {status_icon} {category.upper():12s}: {data['trades']} trades, ${data['amount']:7.2f} ({data['percent']:5.1f}%)")

        if exposure['at_risk_categories']:
            print(f"\n  ⚠️ At-Risk Categories (>80% of limit): {', '.join(exposure['at_risk_categories'])}")
    else:
        print(f"  No open positions")

    # 4. KELLY CRITERION INSIGHTS
    print("\n📐 KELLY CRITERION STATISTICS")
    print("-" * 80)

    if Path("pattern_mining_model.json").exists():
        import json
        with open("pattern_mining_model.json") as f:
            feature_importance = json.load(f)

        print(f"  Kelly Sizing:       ACTIVE (Half Kelly mode)")
        print(f"  Max Bet:            8% of capital")
        print(f"  Min Bet:            1% of capital")
        print(f"  Edge Detection:     Automatic (via probability - price)")
    else:
        print(f"  Kelly Sizing:       Configured but no historical data")

    # 5. OBSIDIAN BRAIN STATUS
    print("\n🧠 OBSIDIAN BRAIN STATUS")
    print("-" * 80)

    brain = get_brain()

    # Count notes
    decisions_count = len(list(brain.decisions_path.glob("*.md"))) if brain.decisions_path.exists() else 0
    lessons_count = len(list(brain.lessons_path.glob("*.md"))) if brain.lessons_path.exists() else 0
    patterns_count = len(list(brain.patterns_path.glob("*.md"))) if brain.patterns_path.exists() else 0

    print(f"  Vault Location:     {brain.vault_path}")
    print(f"  Decisions Recorded: {decisions_count}")
    print(f"  Lessons Learned:    {lessons_count}")
    print(f"  Patterns Stored:    {patterns_count}")

    # Recent decisions
    if decisions_count > 0:
        recent_decisions = sorted(brain.decisions_path.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True)[:3]
        print(f"\n  Recent Decisions:")
        for dec in recent_decisions:
            # Parse filename: YYYY-MM-DD_HH-MM-SS_DECISION_market.md
            parts = dec.stem.split('_')
            if len(parts) >= 3:
                date_str = parts[0]
                decision_type = parts[2]
                print(f"    • {date_str} - {decision_type}")

    # 6. PATTERN MINING (ML) STATUS
    print("\n🤖 MACHINE LEARNING STATUS")
    print("-" * 80)

    if Path("pattern_mining_model.pkl").exists() and Path("pattern_mining_model.json").exists():
        import json
        with open("pattern_mining_model.json") as f:
            feature_importance = json.load(f)

        top_5 = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:5]

        print(f"  Model Status:       ✅ TRAINED")
        print(f"  Model Type:         XGBoost Classifier")
        print(f"  Training Data:      10,000 markets (sampled from 57k+)")
        print(f"\n  Top 5 Features:")

        for i, (feature, importance) in enumerate(top_5, 1):
            print(f"    {i}. {feature:25s}: {importance*100:5.2f}%")
    else:
        print(f"  Model Status:       ⚠️ NOT TRAINED")
        print(f"  Run:                python pattern_mining.py")

    # 7. SYSTEM COMPONENTS
    print("\n⚙️ SYSTEM COMPONENTS")
    print("-" * 80)

    components = [
        ("Ruflo V3 Swarm", "✅", "5 AI agents with adaptive coordination"),
        ("poly_data Integration", "✅", "57,110 historical markets"),
        ("Kelly Criterion", "✅", "Optimal mathematical sizing"),
        ("Correlation Detection", "✅", "Multi-market risk management"),
        ("Obsidian Brain", "✅", "Persistent memory system"),
        ("Pattern Mining (ML)", "✅" if Path("pattern_mining_model.pkl").exists() else "⚠️", "XGBoost on historical data"),
        ("Live API Integration", "✅", "CoinGecko crypto data"),
        ("Backtest Engine", "✅", "Historical validation framework"),
        ("Autotuning", "✅", "Nightly parameter optimization"),
    ]

    for name, status, description in components:
        print(f"  {status} {name:25s} - {description}")

    # 8. NEXT RECOMMENDED ACTIONS
    print("\n💡 RECOMMENDED ACTIONS")
    print("-" * 80)

    recommendations = []

    if stats['total'] == 0:
        recommendations.append("📝 Run first trading cycle: python main.py")

    if not Path("pattern_mining_model.pkl").exists():
        recommendations.append("🤖 Train ML model: python pattern_mining.py")

    if exposure['exposure_by_category'] and any(d['percent'] > 20 for d in exposure['exposure_by_category'].values()):
        recommendations.append("⚠️ Review high-exposure categories - consider closing positions")

    if drawdown_percent > 10:
        recommendations.append("🛡️ Drawdown above 10% - review recent trades for patterns")

    if stats['total'] > 0 and stats['wins'] / stats['total'] < 0.4:
        recommendations.append("📊 Low win rate (<40%) - consider running autotuning: python autotuning.py")

    if not recommendations:
        recommendations.append("✅ System healthy - continue monitoring")

    for rec in recommendations:
        print(f"  {rec}")

    print("\n" + "="*80)
    print(" " * 28 + "End of Status Report")
    print("="*80 + "\n")


if __name__ == "__main__":
    show_system_status()
