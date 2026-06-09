"""
Full Automation Mode - Zero Manual Intervention

Automated end-to-end trading system:
1. Auto-discovery of new markets (daily)
2. Auto-analysis with all intelligence sources
3. Auto-execute with risk management
4. Auto-reflection and learning
5. Daily reports via console/file

Usage:
    python full_automation.py --mode daemon --report-email your@email.com
"""

import os
import sys
import time
import schedule
import argparse
from datetime import datetime, timedelta
import json
from typing import Dict, List

# Import all system components
from memory import init_db, get_stats
from markets import get_active_markets, filter_by_specialty
from trader import show_portfolio

# Optional imports
try:
    from main import trading_cycle
except ImportError:
    trading_cycle = None

try:
    from reflection import run_reflection_cycle
except ImportError:
    run_reflection_cycle = None

try:
    from autotuning import run_autotuning_cycle
except ImportError:
    run_autotuning_cycle = None


class FullAutomation:
    """
    Full automation orchestrator.
    """

    def __init__(self, config: Dict):
        self.config = config
        self.running = False
        self.last_cycle = None
        self.daily_report = []

        print("="*70)
        print("FULL AUTOMATION MODE")
        print("="*70)
        print(f"Config: {json.dumps(config, indent=2)}")
        print("="*70)

    def start(self):
        """Start automation daemon."""
        self.running = True

        # Initialize database
        init_db()

        # Schedule tasks
        self._schedule_tasks()

        print("\n🤖 Full Automation STARTED")
        print("   Press Ctrl+C to stop\n")

        # Run immediately
        if self.config.get('run_immediately'):
            self.run_trading_cycle()

        # Main loop
        try:
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute

        except KeyboardInterrupt:
            print("\n\n🛑 Stopping automation...")
            self.stop()

    def stop(self):
        """Stop automation."""
        self.running = False

        # Generate final report
        self.generate_daily_report()

        print("✅ Automation stopped")

    def _schedule_tasks(self):
        """Schedule all automated tasks."""
        config = self.config

        # Trading cycles
        if config.get('trading_enabled', True):
            cycle_interval = config.get('cycle_interval_minutes', 30)
            schedule.every(cycle_interval).minutes.do(self.run_trading_cycle)
            print(f"   ✅ Trading cycles scheduled: every {cycle_interval} minutes")

        # Reflection
        if config.get('reflection_enabled', True):
            schedule.every().day.at("14:00").do(self.run_reflection)
            print(f"   ✅ Reflection scheduled: daily at 14:00")

        # Autotuning
        if config.get('autotuning_enabled', True):
            schedule.every().day.at("00:00").do(self.run_autotuning)
            print(f"   ✅ Autotuning scheduled: daily at 00:00")

        # Daily report
        if config.get('daily_report_enabled', True):
            report_time = config.get('daily_report_time', "23:00")
            schedule.every().day.at(report_time).do(self.generate_daily_report)
            print(f"   ✅ Daily report scheduled: {report_time}")

    def run_trading_cycle(self):
        """Run one trading cycle."""
        print(f"\n{'='*70}")
        print(f"TRADING CYCLE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}")

        if not trading_cycle:
            print("⚠️ Trading cycle function not available")
            return

        try:
            # Run trading cycle
            result = trading_cycle()

            # Log result
            self.daily_report.append({
                'type': 'trading_cycle',
                'timestamp': datetime.now().isoformat(),
                'result': result
            })

            self.last_cycle = datetime.now()

            print(f"✅ Trading cycle complete")

        except Exception as e:
            print(f"ERROR in trading cycle: {e}")
            self.daily_report.append({
                'type': 'error',
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            })

    def run_reflection(self):
        """Run reflection cycle."""
        print(f"\n{'='*70}")
        print(f"REFLECTION CYCLE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}")

        if not run_reflection_cycle:
            print("⚠️ Reflection function not available")
            return

        try:
            lessons = run_reflection_cycle()

            self.daily_report.append({
                'type': 'reflection',
                'timestamp': datetime.now().isoformat(),
                'lessons_learned': len(lessons)
            })

            print(f"✅ Reflection complete: {len(lessons)} lessons learned")

        except Exception as e:
            print(f"ERROR in reflection: {e}")

    def run_autotuning(self):
        """Run autotuning cycle."""
        print(f"\n{'='*70}")
        print(f"AUTOTUNING CYCLE - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}")

        if not run_autotuning_cycle:
            print("⚠️ Autotuning function not available")
            return

        try:
            adjustments = run_autotuning_cycle()

            self.daily_report.append({
                'type': 'autotuning',
                'timestamp': datetime.now().isoformat(),
                'adjustments': adjustments
            })

            print(f"✅ Autotuning complete: {len(adjustments)} adjustments")

        except Exception as e:
            print(f"ERROR in autotuning: {e}")

    def generate_daily_report(self):
        """Generate daily performance report."""
        print(f"\n{'='*70}")
        print(f"DAILY REPORT - {datetime.now().strftime('%Y-%m-%d')}")
        print(f"{'='*70}")

        # Get stats
        stats = get_stats()

        # Count today's activities
        today = datetime.now().date()
        today_activities = [
            a for a in self.daily_report
            if datetime.fromisoformat(a['timestamp']).date() == today
        ]

        # Print report
        print(f"\n📊 Performance Stats:")
        print(f"   Total Trades: {stats['total']}")
        print(f"   Wins: {stats['wins']}")
        print(f"   Losses: {stats['losses']}")
        print(f"   Win Rate: {stats['win_rate']:.2f}%")
        print(f"   Total P&L: ${stats['total_pnl']:,.2f}")

        print(f"\n🤖 Today's Activities:")
        print(f"   Trading Cycles: {len([a for a in today_activities if a['type'] == 'trading_cycle'])}")
        print(f"   Reflections: {len([a for a in today_activities if a['type'] == 'reflection'])}")
        print(f"   Autotuning: {len([a for a in today_activities if a['type'] == 'autotuning'])}")
        print(f"   Errors: {len([a for a in today_activities if a['type'] == 'error'])}")

        # Show portfolio
        print(f"\n💼 Current Portfolio:")
        show_portfolio()

        # Save report
        report_file = f"daily_report_{today.strftime('%Y-%m-%d')}.json"
        with open(report_file, 'w') as f:
            json.dump({
                'date': today.isoformat(),
                'stats': stats,
                'activities': today_activities
            }, f, indent=2, default=str)

        print(f"\n✅ Report saved to: {report_file}")

        # Clear daily report
        self.daily_report = [a for a in self.daily_report if datetime.fromisoformat(a['timestamp']).date() > today - timedelta(days=7)]


# ============================================
# CLI
# ============================================

def main():
    parser = argparse.ArgumentParser(description='Full Automation Mode')
    parser.add_argument('--mode', type=str, default='daemon', choices=['daemon', 'once'], help='Daemon or run once')
    parser.add_argument('--cycle-interval', type=int, default=30, help='Trading cycle interval (minutes)')
    parser.add_argument('--skip-trading', action='store_true', help='Skip trading (monitoring only)')
    parser.add_argument('--skip-autotuning', action='store_true', help='Skip autotuning')
    parser.add_argument('--run-immediately', action='store_true', help='Run trading cycle immediately')

    args = parser.parse_args()

    # Build config
    config = {
        'trading_enabled': not args.skip_trading,
        'reflection_enabled': True,
        'autotuning_enabled': not args.skip_autotuning,
        'daily_report_enabled': True,
        'cycle_interval_minutes': args.cycle_interval,
        'run_immediately': args.run_immediately
    }

    # Initialize automation
    automation = FullAutomation(config)

    if args.mode == 'daemon':
        # Run as daemon
        automation.start()
    else:
        # Run once
        automation.run_trading_cycle()
        automation.generate_daily_report()


if __name__ == "__main__":
    main()
