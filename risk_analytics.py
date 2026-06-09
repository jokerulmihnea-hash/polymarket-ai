"""
Risk Analytics Dashboard

Analyzes portfolio risk metrics:
- Correlation between markets
- Diversification score
- Risk-adjusted returns (Sharpe ratio)
- Drawdown analysis
- Category exposure
- Win rate by category

Usage:
    python risk_analytics.py
"""

import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except:
    pass

import sqlite3
import json
from collections import defaultdict
import math

def get_trades_from_db():
    """Get all trades from database"""
    conn = sqlite3.connect('polymarket_ai.db')
    c = conn.cursor()
    c.execute('''
        SELECT market_question, specialty, direction, bet_amount,
               confidence_score, resolved, resolution, pnl, timestamp
        FROM predictions
        ORDER BY timestamp DESC
    ''')
    rows = c.fetchall()
    conn.close()

    trades = []
    for row in rows:
        trades.append({
            'market': row[0],
            'specialty': row[1],
            'direction': row[2],
            'bet_amount': row[3],
            'confidence': row[4],
            'resolved': row[5],
            'resolution': row[6],
            'pnl': row[7],
            'timestamp': row[8]
        })
    return trades

def analyze_correlation(trades):
    """Analyze correlation between categories"""
    # Group by category
    category_pnl = defaultdict(list)
    for trade in trades:
        if trade['resolved']:
            category_pnl[trade['specialty']].append(trade['pnl'])

    correlations = {}
    categories = list(category_pnl.keys())

    for i, cat1 in enumerate(categories):
        for cat2 in categories[i+1:]:
            if len(category_pnl[cat1]) > 1 and len(category_pnl[cat2]) > 1:
                # Simple correlation calculation
                min_len = min(len(category_pnl[cat1]), len(category_pnl[cat2]))
                if min_len > 0:
                    pnl1 = category_pnl[cat1][:min_len]
                    pnl2 = category_pnl[cat2][:min_len]

                    mean1 = sum(pnl1) / len(pnl1)
                    mean2 = sum(pnl2) / len(pnl2)

                    numerator = sum((x - mean1) * (y - mean2) for x, y in zip(pnl1, pnl2))
                    denominator = math.sqrt(
                        sum((x - mean1)**2 for x in pnl1) *
                        sum((y - mean2)**2 for y in pnl2)
                    )

                    if denominator > 0:
                        corr = numerator / denominator
                        correlations[f"{cat1}-{cat2}"] = corr

    return correlations

def calculate_diversification_score(trades):
    """Calculate portfolio diversification score (0-100)"""
    if not trades:
        return 0

    # Count trades per category
    category_count = defaultdict(int)
    category_exposure = defaultdict(float)

    for trade in trades:
        if not trade['resolved']:  # Active trades only
            category_count[trade['specialty']] += 1
            category_exposure[trade['specialty']] += trade['bet_amount']

    if not category_count:
        return 100  # No active trades = fully diversified

    total_trades = sum(category_count.values())
    total_exposure = sum(category_exposure.values())

    # Herfindahl-Hirschman Index (HHI)
    # Lower HHI = more diversified
    hhi_count = sum((count / total_trades) ** 2 for count in category_count.values())
    hhi_exposure = sum((exp / total_exposure) ** 2 for exp in category_exposure.values()) if total_exposure > 0 else 0

    # Convert to 0-100 score (100 = perfect diversification)
    # Perfect diversification across 5 categories = HHI of 0.2
    ideal_hhi = 0.2
    avg_hhi = (hhi_count + hhi_exposure) / 2

    score = max(0, min(100, (1 - avg_hhi / ideal_hhi) * 100))

    return score

def calculate_sharpe_ratio(trades, risk_free_rate=0.02):
    """Calculate Sharpe ratio (risk-adjusted returns)"""
    resolved_trades = [t for t in trades if t['resolved']]

    if len(resolved_trades) < 2:
        return 0

    # Calculate returns
    returns = [t['pnl'] / t['bet_amount'] if t['bet_amount'] > 0 else 0
               for t in resolved_trades]

    if not returns:
        return 0

    mean_return = sum(returns) / len(returns)

    # Calculate standard deviation
    variance = sum((r - mean_return) ** 2 for r in returns) / len(returns)
    std_dev = math.sqrt(variance)

    if std_dev == 0:
        return 0

    # Annualize (assuming 1 trade per week)
    annual_return = mean_return * 52
    annual_std = std_dev * math.sqrt(52)

    sharpe = (annual_return - risk_free_rate) / annual_std if annual_std > 0 else 0

    return sharpe

def analyze_drawdown(trades):
    """Calculate maximum drawdown"""
    if not trades:
        return {"max_drawdown": 0, "current_drawdown": 0}

    # Sort by timestamp
    sorted_trades = sorted(trades, key=lambda x: x['timestamp'])

    capital = 1000  # Starting capital
    peak = capital
    max_drawdown = 0

    for trade in sorted_trades:
        if trade['resolved']:
            capital += trade['pnl']

            if capital > peak:
                peak = capital

            drawdown = (peak - capital) / peak * 100
            max_drawdown = max(max_drawdown, drawdown)

    current_drawdown = (peak - capital) / peak * 100 if peak > 0 else 0

    return {
        "max_drawdown": max_drawdown,
        "current_drawdown": current_drawdown,
        "peak_capital": peak,
        "current_capital": capital
    }

def analyze_win_rate_by_category(trades):
    """Win rate and P&L by category"""
    category_stats = defaultdict(lambda: {"wins": 0, "losses": 0, "total_pnl": 0})

    for trade in trades:
        if trade['resolved']:
            cat = trade['specialty']
            if trade['pnl'] > 0:
                category_stats[cat]['wins'] += 1
            else:
                category_stats[cat]['losses'] += 1
            category_stats[cat]['total_pnl'] += trade['pnl']

    results = {}
    for cat, stats in category_stats.items():
        total = stats['wins'] + stats['losses']
        win_rate = stats['wins'] / total * 100 if total > 0 else 0
        results[cat] = {
            "win_rate": win_rate,
            "wins": stats['wins'],
            "losses": stats['losses'],
            "total_pnl": stats['total_pnl']
        }

    return results

def main():
    print("="*70)
    print("RISK ANALYTICS DASHBOARD")
    print("="*70)

    trades = get_trades_from_db()

    if not trades:
        print("\nNo trades found in database.")
        print("Run some backtests or paper trading first.")
        return

    print(f"\nTotal trades in DB: {len(trades)}")
    resolved = [t for t in trades if t['resolved']]
    print(f"Resolved trades: {len(resolved)}")
    print(f"Active trades: {len(trades) - len(resolved)}")

    # 1. Diversification Score
    print("\n" + "="*70)
    print("1. DIVERSIFICATION ANALYSIS")
    print("="*70)

    div_score = calculate_diversification_score(trades)
    print(f"\nDiversification Score: {div_score:.1f}/100")

    if div_score >= 80:
        print("   Status: EXCELLENT - Well diversified")
    elif div_score >= 60:
        print("   Status: GOOD - Reasonably diversified")
    elif div_score >= 40:
        print("   Status: MODERATE - Some concentration risk")
    else:
        print("   Status: POOR - High concentration risk")

    # Category exposure
    category_exposure = defaultdict(float)
    active_trades = [t for t in trades if not t['resolved']]

    for trade in active_trades:
        category_exposure[trade['specialty']] += trade['bet_amount']

    if category_exposure:
        total_exposure = sum(category_exposure.values())
        print("\nCategory Exposure (Active Trades):")
        for cat, exp in sorted(category_exposure.items(), key=lambda x: -x[1]):
            pct = exp / total_exposure * 100 if total_exposure > 0 else 0
            status = "⚠️" if pct > 40 else "✅"
            print(f"   {status} {cat:15} ${exp:,.0f} ({pct:.1f}%)")

    # 2. Risk-Adjusted Returns
    print("\n" + "="*70)
    print("2. RISK-ADJUSTED RETURNS (SHARPE RATIO)")
    print("="*70)

    sharpe = calculate_sharpe_ratio(trades)
    print(f"\nSharpe Ratio: {sharpe:.2f}")

    if sharpe >= 2.0:
        print("   Status: EXCELLENT - Very strong risk-adjusted returns")
    elif sharpe >= 1.0:
        print("   Status: GOOD - Solid risk-adjusted returns")
    elif sharpe >= 0.5:
        print("   Status: ACCEPTABLE - Moderate risk-adjusted returns")
    else:
        print("   Status: POOR - Weak risk-adjusted returns")

    print("\nInterpretation:")
    print("   Sharpe > 2.0: Exceptional (top 5% of strategies)")
    print("   Sharpe > 1.0: Good (better than most)")
    print("   Sharpe > 0.5: Acceptable")
    print("   Sharpe < 0.5: Needs improvement")

    # 3. Drawdown Analysis
    print("\n" + "="*70)
    print("3. DRAWDOWN ANALYSIS")
    print("="*70)

    dd = analyze_drawdown(trades)
    print(f"\nMax Drawdown: {dd['max_drawdown']:.2f}%")
    print(f"Current Drawdown: {dd['current_drawdown']:.2f}%")
    print(f"Peak Capital: ${dd['peak_capital']:.2f}")
    print(f"Current Capital: ${dd['current_capital']:.2f}")

    if dd['max_drawdown'] < 10:
        print("\n   Status: EXCELLENT - Low drawdown")
    elif dd['max_drawdown'] < 20:
        print("\n   Status: GOOD - Acceptable drawdown")
    elif dd['max_drawdown'] < 30:
        print("\n   Status: MODERATE - Watch closely")
    else:
        print("\n   Status: HIGH RISK - Reduce position sizes")

    # 4. Win Rate by Category
    print("\n" + "="*70)
    print("4. PERFORMANCE BY CATEGORY")
    print("="*70)

    cat_stats = analyze_win_rate_by_category(trades)

    if cat_stats:
        print("\nCategory          Win Rate    W/L     P&L")
        print("-" * 50)
        for cat, stats in sorted(cat_stats.items(), key=lambda x: -x[1]['win_rate']):
            status = "✅" if stats['win_rate'] >= 70 else "⚠️" if stats['win_rate'] >= 50 else "❌"
            print(f"{status} {cat:15} {stats['win_rate']:6.1f}%   {stats['wins']}/{stats['losses']}   ${stats['total_pnl']:+7.2f}")

    # 5. Correlation Analysis
    print("\n" + "="*70)
    print("5. CATEGORY CORRELATION")
    print("="*70)

    correlations = analyze_correlation(trades)

    if correlations:
        print("\nCorrelation between categories:")
        print("(High correlation = moves together = less diversification)")
        print()
        for pair, corr in sorted(correlations.items(), key=lambda x: -abs(x[1])):
            if abs(corr) > 0.5:
                status = "⚠️"
            else:
                status = "✅"
            print(f"   {status} {pair:30} {corr:+.2f}")
    else:
        print("\nNot enough data for correlation analysis.")

    # Summary & Recommendations
    print("\n" + "="*70)
    print("RECOMMENDATIONS")
    print("="*70)

    recommendations = []

    if div_score < 60:
        recommendations.append("⚠️ Increase diversification - spread trades across more categories")

    if sharpe < 1.0:
        recommendations.append("⚠️ Improve risk-adjusted returns - consider higher confidence threshold")

    if dd['max_drawdown'] > 20:
        recommendations.append("⚠️ Reduce position sizes - max drawdown too high")

    for cat, stats in cat_stats.items():
        if stats['win_rate'] < 50 and stats['wins'] + stats['losses'] >= 3:
            recommendations.append(f"❌ Avoid {cat} markets - win rate below 50%")

    if not recommendations:
        recommendations.append("✅ Portfolio risk metrics look good!")

    for rec in recommendations:
        print(f"\n{rec}")

    print("\n" + "="*70)

if __name__ == "__main__":
    main()
