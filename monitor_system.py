"""
Automatic Monitoring System - verific  AI-ul automat!

Ruleaz   n background  i verific :
- Dac  continuous mode  nc  ruleaz 
- C te lec ii noi s-au ad ugat
- Dac  sunt erori
- Performance metrics
- Alerteaz  dac  ceva nu merge
"""

import time
import sqlite3
import os
import json
from datetime import datetime, timedelta
from pathlib import Path


class SystemMonitor:
    """Monitoring automat pentru Polymarket AI."""

    def __init__(self, check_interval_minutes=30):
        self.check_interval = check_interval_minutes * 60  # Convert to seconds
        self.log_file = Path("monitoring_log.txt")
        self.alerts_file = Path("monitoring_alerts.txt")
        self.last_lesson_count = 0
        self.last_check = datetime.now()
        self.alerts = []

    def check_database(self):
        """Verific  database status."""
        try:
            conn = sqlite3.connect('polymarket_ai.db')
            cursor = conn.cursor()

            # Total lessons
            cursor.execute('SELECT COUNT(*) FROM lessons')
            total_lessons = cursor.fetchone()[0]

            # New lessons since last check
            new_lessons = total_lessons - self.last_lesson_count
            self.last_lesson_count = total_lessons

            conn.close()

            return {
                'status': 'OK',
                'total_lessons': total_lessons,
                'new_lessons': new_lessons,
                'growth_rate': new_lessons / (self.check_interval / 3600) if self.check_interval > 0 else 0
            }
        except Exception as e:
            return {
                'status': 'ERROR',
                'error': str(e)
            }

    def check_continuous_mode(self):
        """Verific  dac  continuous mode  nc  ruleaz ."""
        # Check for python process running main.py
        import subprocess
        try:
            result = subprocess.run(['tasklist'], capture_output=True, text=True)
            python_processes = [line for line in result.stdout.split('\n') if 'python' in line.lower()]

            if python_processes:
                return {'status': 'RUNNING', 'count': len(python_processes)}
            else:
                return {'status': 'STOPPED', 'alert': 'Continuous mode may have stopped!'}
        except Exception as e:
            return {'status': 'UNKNOWN', 'error': str(e)}

    def check_obsidian_brain(self):
        """Verific  Obsidian Brain growth."""
        try:
            vault_path = Path("C:/Users/Myria/Documents/obsidian-vault/Polymarket-AI")

            if not vault_path.exists():
                return {'status': 'WARNING', 'message': 'Obsidian vault not found'}

            decisions = len(list((vault_path / "Decisions").glob("*.md")))
            lessons = len(list((vault_path / "Lessons").glob("*.md")))

            return {
                'status': 'OK',
                'decisions': decisions,
                'lessons': lessons
            }
        except Exception as e:
            return {'status': 'ERROR', 'error': str(e)}

    def generate_alert(self, alert_type, message):
        """Genereaz  alert ."""
        alert = {
            'timestamp': datetime.now().isoformat(),
            'type': alert_type,
            'message': message
        }
        self.alerts.append(alert)

        # Save to file
        with open(self.alerts_file, 'a') as f:
            f.write(f"[{alert['timestamp']}] {alert_type}: {message}\n")

        print(f"\n  ALERT: {alert_type}")
        print(f"   {message}\n")

    def run_check(self):
        """Ruleaz  o verificare complet ."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n{'='*70}")
        print(f"SYSTEM CHECK - {timestamp}")
        print(f"{'='*70}")

        # Check database
        db_status = self.check_database()
        print(f"\n  Database Status: {db_status['status']}")
        if db_status['status'] == 'OK':
            print(f"   Total lessons: {db_status['total_lessons']}")
            print(f"   New lessons: {db_status['new_lessons']}")
            print(f"   Growth rate: {db_status['growth_rate']:.1f} lessons/hour")

            # Alert if no growth
            if db_status['new_lessons'] == 0 and datetime.now() - self.last_check > timedelta(hours=2):
                self.generate_alert('NO_GROWTH', 'Database not growing - system may be stuck!')
        else:
            self.generate_alert('DATABASE_ERROR', db_status.get('error', 'Unknown error'))

        # Check continuous mode
        process_status = self.check_continuous_mode()
        print(f"\n  Continuous Mode: {process_status['status']}")
        if process_status['status'] == 'STOPPED':
            self.generate_alert('PROCESS_STOPPED', 'Continuous mode stopped!')
        elif process_status['status'] == 'RUNNING':
            print(f"   Python processes: {process_status['count']}")

        # Check Obsidian Brain
        brain_status = self.check_obsidian_brain()
        print(f"\n  Obsidian Brain: {brain_status['status']}")
        if brain_status['status'] == 'OK':
            print(f"   Decisions: {brain_status['decisions']}")
            print(f"   Lessons: {brain_status['lessons']}")

        # Save log
        log_entry = {
            'timestamp': timestamp,
            'database': db_status,
            'process': process_status,
            'brain': brain_status
        }

        with open(self.log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')

        self.last_check = datetime.now()
        print(f"\n  Check complete. Next check in {self.check_interval/60:.0f} minutes.")
        print(f"{'='*70}\n")

    def run_forever(self):
        """Ruleaz  monitoring continuu."""
        print("="*70)
        print("POLYMARKET AI - AUTOMATIC MONITORING STARTED")
        print("="*70)
        print(f"Check interval: {self.check_interval/60:.0f} minutes")
        print(f"Log file: {self.log_file}")
        print(f"Alerts file: {self.alerts_file}")
        print("\nPress Ctrl+C to stop monitoring...")
        print("="*70)

        try:
            while True:
                self.run_check()
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            print("\n\n  Monitoring stopped by user.")
            print(f"Total alerts: {len(self.alerts)}")
            if self.alerts:
                print("\nRecent alerts:")
                for alert in self.alerts[-5:]:
                    print(f"  - {alert['type']}: {alert['message']}")


# ============================================
# QUICK CHECK (nu ruleaz  forever)
# ============================================

def quick_check():
    """Verificare rapid  (o singur  dat )."""
    monitor = SystemMonitor()
    monitor.run_check()

    if monitor.alerts:
        print("\n  ALERTS:")
        for alert in monitor.alerts:
            print(f"  - {alert['type']}: {alert['message']}")
    else:
        print("\n  All systems OK!")


# ============================================
# MAIN
# ============================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "quick":
        # Quick check mode
        quick_check()
    else:
        # Continuous monitoring mode
        monitor = SystemMonitor(check_interval_minutes=30)  # Check every 30 min
        monitor.run_forever()
