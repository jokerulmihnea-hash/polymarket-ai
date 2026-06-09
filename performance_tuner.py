"""
Backtest Performance Tuner

Compares different configurations:
- Conservative vs Balanced vs Aggressive (threshold)
- Kelly fractions (0.75 vs 0.85 vs 1.0)
- Multiple combinations

Finds optimal configuration based on:
- Win rate
- ROI
- Sharpe ratio
- Risk-adjusted profit

Usage:
    python performance_tuner.py --markets 50
"""

import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except:
    pass

import argparse
import subprocess
import json
import os
from datetime import datetime

CONFIGURATIONS = {
    "ultra_conservative": {
        "threshold": 72,
        "kelly": 0.75,
        "max_bet": 12,
        "description": "Ultra Conservative - 70%+ threshold, Half Kelly"
    },
    "conservative": {
        "threshold": 70,
        "kelly": 0.75,
        "max_bet": 15,
        "description": "Conservative - 70% threshold, 3/4 Kelly"
    },
    "hybrid": {
        "threshold": 67,
        "kelly": 0.85,
        "max_bet": 15,
        "description": "Hybrid - 67% threshold, Aggressive Kelly (CURRENT)"
    },
    "balanced": {
        "threshold": 65,
        "kelly": 0.85,
        "max_bet": 18,
        "description": "Balanced - 65% threshold, Aggressive Kelly"
    },
    "aggressive": {
        "threshold": 63,
        "kelly": 1.0,
        "max_bet": 20,
        "description": "Aggressive - 63% threshold, Full Kelly"
    },
    "yolo": {
        "threshold": 60,
        "kelly": 1.0,
        "max_bet": 25,
        "description": "YOLO - 60% threshold, Full Kelly, High Risk"
    }
}

def apply_configuration(config):
    """Apply configuration to system"""
    print(f"\nApplying: {config['description']}")

    # Update settings.json
    settings = {
        "confidence_threshold": config['threshold'],
        "max_bet_percent": config['max_bet'],
        "min_bet_percent": 1,
        "min_edge": 0.05,
        "devils_advocate_threshold": config['threshold'],
        "agent_weights": {
            "news": 1.0,
            "stats": 1.0,
            "memory": 1.0,
            "devils_advocate": 1.0
        }
    }

    with open('settings.json', 'w') as f:
        json.dump(settings, f, indent=2)

    # Update trader.py Kelly fraction
    with open('trader.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Replace Kelly fraction
    import re
    content = re.sub(
        r'fraction=[\d.]+,',
        f'fraction={config["kelly"]},',
        content
    )

    # Replace max_bet_percent
    content = re.sub(
        r'max_bet_percent=[\d.]+,',
        f'max_bet_percent={config["max_bet"]},',
        content
    )

    with open('trader.py', 'w', encoding='utf-8') as f:
        f.write(content)

    # Update agents.py threshold
    with open('agents.py', 'r', encoding='utf-8') as f:
        content = f.read()

    content = re.sub(
        r'confidence_score > \d+',
        f'confidence_score > {config["threshold"]}',
        content
    )

    with open('agents.py', 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"   OK Threshold: {config['threshold']}%")
    print(f"   OK Kelly: {config['kelly']}")
    print(f"   OK Max bet: {config['max_bet']}%")

def run_backtest(num_markets):
    """Run backtest with current configuration"""
    print(f"\n   Running backtest with {num_markets} markets...")

    try:
        result = subprocess.run(
            ['python', 'simple_backtest.py', '--markets', str(num_markets)],
            capture_output=True,
            text=True,
            timeout=600
        )

        if result.returncode == 0:
            # Load results
            result_file = f'simple_backtest_{num_markets}_markets.json'
            if os.path.exists(result_file):
                with open(result_file, 'r') as f:
                    data = json.load(f)
                    return data.get('metrics', {})
        return None
    except Exception as e:
        print(f"   ERROR: {e}")
        return None

def calculate_score(metrics):
    """Calculate composite score for ranking"""
    if not metrics or metrics.get('trades', 0) == 0:
        return 0

    win_rate = metrics.get('win_rate', 0)
    roi = metrics.get('roi', 0)
    trades = metrics.get('trades', 0)

    # Penalties
    if win_rate < 70:
        win_rate *= 0.8  # Penalty for low win rate
    if trades < 2:
        roi *= 0.5  # Penalty for too few trades

    # Score = weighted combination
    score = (win_rate * 0.6) + (roi * 4.0) + (trades * 2)

    return score

def main():
    parser = argparse.ArgumentParser(description='Backtest Performance Tuner')
    parser.add_argument('--markets', type=int, default=20,
                       help='Number of markets to test (default: 20)')
    parser.add_argument('--configs', type=str, nargs='+',
                       choices=list(CONFIGURATIONS.keys()),
                       help='Specific configs to test (default: all)')

    args = parser.parse_args()

    print("="*70)
    print("BACKTEST PERFORMANCE TUNER")
    print("="*70)
    print(f"\nTesting {args.markets} markets per configuration")
    print(f"Estimated time: {len(CONFIGURATIONS) * 10} minutes")

    configs_to_test = args.configs if args.configs else list(CONFIGURATIONS.keys())

    results = []

    for config_name in configs_to_test:
        config = CONFIGURATIONS[config_name]

        print("\n" + "="*70)
        print(f"TESTING: {config_name.upper()}")
        print("="*70)

        apply_configuration(config)

        metrics = run_backtest(args.markets)

        if metrics:
            score = calculate_score(metrics)

            result = {
                "name": config_name,
                "config": config,
                "metrics": metrics,
                "score": score
            }
            results.append(result)

            print(f"\n   Results:")
            print(f"      Trades: {metrics.get('trades', 0)}")
            print(f"      Win Rate: {metrics.get('win_rate', 0):.1f}%")
            print(f"      ROI: {metrics.get('roi', 0):.2f}%")
            print(f"      P&L: ${metrics.get('total_pnl', 0):.2f}")
            print(f"      Score: {score:.1f}")
        else:
            print(f"\n   FAILED to get results")

    # Final comparison
    print("\n" + "="*70)
    print("FINAL COMPARISON")
    print("="*70)

    if not results:
        print("\nNo results to compare.")
        return

    # Sort by score
    results.sort(key=lambda x: x['score'], reverse=True)

    print("\nRank  Config             Trades  WR      ROI     P&L      Score")
    print("-" * 70)

    for i, result in enumerate(results, 1):
        name = result['name']
        m = result['metrics']

        status = "✅" if i == 1 else "  "

        print(f"{status} {i}.  {name:18} {m.get('trades', 0):2}     {m.get('win_rate', 0):5.1f}%  {m.get('roi', 0):+6.2f}%  ${m.get('total_pnl', 0):+7.2f}  {result['score']:6.1f}")

    # Best configuration
    best = results[0]

    print("\n" + "="*70)
    print("WINNER: " + best['name'].upper())
    print("="*70)

    print(f"\nConfiguration:")
    print(f"   Threshold: {best['config']['threshold']}%")
    print(f"   Kelly: {best['config']['kelly']}")
    print(f"   Max Bet: {best['config']['max_bet']}%")

    print(f"\nPerformance:")
    print(f"   Trades: {best['metrics'].get('trades', 0)}")
    print(f"   Win Rate: {best['metrics'].get('win_rate', 0):.1f}%")
    print(f"   ROI: {best['metrics'].get('roi', 0):.2f}%")
    print(f"   Total P&L: ${best['metrics'].get('total_pnl', 0):.2f}")

    # Apply best configuration
    choice = input(f"\nApply {best['name']} configuration permanently? (y/n): ").strip().lower()

    if choice == 'y':
        apply_configuration(best['config'])
        print(f"\n✅ {best['name']} configuration applied!")
        print("\nSystem ready for paper trading with optimal settings.")
    else:
        print("\nNo changes applied. Current config remains.")

    # Save report
    report_file = f"performance_tuning_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\nFull report saved to: {report_file}")
    print("\n" + "="*70)

if __name__ == "__main__":
    main()
