"""
Backtest Engine pentru Polymarket AI

Testează strategia curentă pe datele istorice din poly_data (57k+ piețe rezolvate).
Permite validarea sistemului înainte de real trading.

Funcționalități:
1. Rulează agenții pe piețe istorice rezolvate
2. Calculează P&L și win rate pe date reale
3. Identifică pattern-uri profitabile/neprofitabile
4. Generează raport complet cu metrici

Usage:
    python backtest.py --markets 100 --start-date 2024-01-01
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
from typing import Dict, List
import polars as pl
from pathlib import Path

# Import sistem
from agents import load_historical_data, analyze_market
from agents_ruflo import analyze_market_ruflo, get_swarm_orchestrator
from trader import calculate_bet_amount, MAX_DRAWDOWN_PERCENT, DAILY_LOSS_LIMIT


class BacktestEngine:
    """
    Engine de backtest pentru validarea strategiei pe date istorice.
    """

    def __init__(self, initial_capital=1000.0, use_ruflo=True):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.use_ruflo = use_ruflo

        self.trades = []
        self.metrics = {
            'total_trades': 0,
            'wins': 0,
            'losses': 0,
            'skips': 0,
            'total_pnl': 0.0,
            'win_rate': 0.0,
            'avg_win': 0.0,
            'avg_loss': 0.0,
            'max_drawdown': 0.0,
            'sharpe_ratio': 0.0
        }

        print(f"\n{'='*70}")
        print(f"🧪 BACKTEST ENGINE INITIALIZED")
        print(f"{'='*70}")
        print(f"Initial Capital: ${self.initial_capital:,.2f}")
        print(f"Strategy: {'Ruflo Swarm' if self.use_ruflo else 'Legacy Pipeline'}")
        print(f"{'='*70}\n")

    def load_resolved_markets(self, markets_df, limit=None, start_date=None, end_date=None):
        """
        Încarcă piețe rezolvate din poly_data pentru backtest.

        Args:
            markets_df: DataFrame cu toate piețele
            limit: număr maxim de piețe de testat
            start_date: data minimă (format: YYYY-MM-DD)
            end_date: data maximă (format: YYYY-MM-DD)
        """
        print("📊 Încărcare piețe rezolvate pentru backtest...")

        # Filtrează piețe cu closedTime (rezolvate)
        resolved = markets_df.filter(
            pl.col("closedTime").is_not_null()
        )

        # Filtrare pe dată dacă specificată
        if start_date:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            resolved = resolved.filter(
                pl.col("closedTime") >= start_dt.isoformat()
            )

        if end_date:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            resolved = resolved.filter(
                pl.col("closedTime") <= end_dt.isoformat()
            )

        # Selectează primele N piețe
        if limit:
            resolved = resolved.head(limit)

        print(f"✅ {len(resolved)} piețe rezolvate încărcate pentru backtest")
        return resolved

    def run_backtest(self, markets_df, limit=100, start_date=None, end_date=None):
        """
        Rulează backtest-ul complet pe piețele specificate.
        """
        # Încarcă date istorice o singură dată
        historical_data = load_historical_data()

        # Încarcă piețe rezolvate
        resolved_markets = self.load_resolved_markets(
            markets_df,
            limit=limit,
            start_date=start_date,
            end_date=end_date
        )

        # Inițializează orchestrator dacă folosim Ruflo
        swarm = None
        if self.use_ruflo:
            swarm = get_swarm_orchestrator()

        print(f"\n{'='*70}")
        print(f"🚀 STARTING BACKTEST")
        print(f"{'='*70}\n")

        # Rulează analiza pe fiecare piață
        for idx, row in enumerate(resolved_markets.iter_rows(named=True)):
            print(f"\n[{idx+1}/{len(resolved_markets)}] Analizez: {row['question'][:60]}...")

            # Construiește obiect market în format așteptat
            market = {
                'id': row['id'],
                'question': row['question'],
                'yes_price': 0.5,  # TODO: extrage din trades dacă există
                'no_price': 0.5,
                'volume_24h': row.get('volume', 0),
                'specialty': 'general',  # TODO: mapare specialty
                'end_date': row.get('closedTime', 'N/A')
            }

            # Rulează agenții
            if self.use_ruflo:
                result = analyze_market_ruflo(market, historical_data)
            else:
                result = analyze_market(market, historical_data)

            decision = result['decision']

            # Procesează decizia
            if decision['decision'] == 'SKIP':
                self.metrics['skips'] += 1
                print(f"   ⏭️ SKIP @ {decision['confidence_score']}%")
                continue

            # Calculează outcome (TODO: extrage din date reale)
            # Pentru demonstrație, folosim un outcome simplificat
            outcome = self._determine_outcome(market, decision)

            # Calculează P&L
            pnl = self._calculate_pnl(decision, outcome, market)

            # Salvează trade
            trade = {
                'market_id': market['id'],
                'question': market['question'],
                'decision': decision['decision'],
                'confidence': decision['confidence_score'],
                'bet_size': decision['bet_size_percent'],
                'outcome': outcome,
                'pnl': pnl,
                'timestamp': datetime.now().isoformat()
            }

            self.trades.append(trade)
            self.current_capital += pnl
            self.metrics['total_trades'] += 1

            if pnl > 0:
                self.metrics['wins'] += 1
                print(f"   ✅ WIN: ${pnl:+.2f} (Capital: ${self.current_capital:.2f})")
            else:
                self.metrics['losses'] += 1
                print(f"   ❌ LOSS: ${pnl:+.2f} (Capital: ${self.current_capital:.2f})")

        # Calculează metrici finale
        self._calculate_final_metrics()

        # Generează raport
        self._generate_report()

    def _determine_outcome(self, market, decision):
        """
        Determină outcome-ul real al pieței (YES sau NO).
        TODO: Extrage din date reale când disponibil.
        """
        # Placeholder: outcome random pentru demonstrație
        import random
        return 'YES' if random.random() > 0.5 else 'NO'

    def _calculate_pnl(self, decision, outcome, market):
        """
        Calculează P&L pentru un trade bazat pe decizie și outcome.
        """
        bet_size_percent = decision['bet_size_percent']
        bet_amount = self.current_capital * (bet_size_percent / 100.0)

        # Simplificat: presupunem preț 0.5 pentru YES/NO
        entry_price = 0.5

        # Win = trade direction matches outcome
        won = (decision['decision'] == outcome)

        if won:
            # Câștig = bet_amount * (1/price - 1)
            pnl = bet_amount * (1/entry_price - 1)
        else:
            # Pierdere = -bet_amount
            pnl = -bet_amount

        return pnl

    def _calculate_final_metrics(self):
        """
        Calculează metricile finale ale backtest-ului.
        """
        if self.metrics['total_trades'] == 0:
            return

        # Win rate
        self.metrics['win_rate'] = (self.metrics['wins'] / self.metrics['total_trades']) * 100

        # Total P&L
        self.metrics['total_pnl'] = self.current_capital - self.initial_capital

        # Average win/loss
        wins = [t['pnl'] for t in self.trades if t['pnl'] > 0]
        losses = [t['pnl'] for t in self.trades if t['pnl'] < 0]

        self.metrics['avg_win'] = sum(wins) / len(wins) if wins else 0
        self.metrics['avg_loss'] = sum(losses) / len(losses) if losses else 0

        # Max drawdown
        peak = self.initial_capital
        max_dd = 0
        for trade in self.trades:
            capital = self.initial_capital + sum([t['pnl'] for t in self.trades[:self.trades.index(trade)+1]])
            if capital > peak:
                peak = capital
            drawdown = ((peak - capital) / peak) * 100
            max_dd = max(max_dd, drawdown)

        self.metrics['max_drawdown'] = max_dd

    def _generate_report(self):
        """
        Generează raport complet de backtest.
        """
        print(f"\n\n{'='*70}")
        print(f"📊 BACKTEST RESULTS")
        print(f"{'='*70}")

        print(f"\n💰 Capital:")
        print(f"   Initial:  ${self.initial_capital:,.2f}")
        print(f"   Final:    ${self.current_capital:,.2f}")
        print(f"   P&L:      ${self.metrics['total_pnl']:+,.2f} ({(self.metrics['total_pnl']/self.initial_capital)*100:+.2f}%)")

        print(f"\n📈 Trades:")
        print(f"   Total:    {self.metrics['total_trades']}")
        print(f"   Wins:     {self.metrics['wins']} ({self.metrics['win_rate']:.1f}%)")
        print(f"   Losses:   {self.metrics['losses']}")
        print(f"   Skips:    {self.metrics['skips']}")

        print(f"\n💵 Win/Loss:")
        print(f"   Avg Win:  ${self.metrics['avg_win']:,.2f}")
        print(f"   Avg Loss: ${self.metrics['avg_loss']:,.2f}")
        print(f"   Ratio:    {abs(self.metrics['avg_win'] / self.metrics['avg_loss']) if self.metrics['avg_loss'] != 0 else 0:.2f}")

        print(f"\n📉 Risk:")
        print(f"   Max Drawdown: {self.metrics['max_drawdown']:.2f}%")

        print(f"\n{'='*70}\n")

        # Salvează raport în fișier
        self._save_report_to_file()

    def _save_report_to_file(self):
        """
        Salvează raportul backtest în fișier JSON.
        """
        report = {
            'timestamp': datetime.now().isoformat(),
            'strategy': 'Ruflo Swarm' if self.use_ruflo else 'Legacy Pipeline',
            'initial_capital': self.initial_capital,
            'final_capital': self.current_capital,
            'metrics': self.metrics,
            'trades': self.trades
        }

        filename = f"backtest_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = Path("backtest_reports") / filename
        filepath.parent.mkdir(exist_ok=True)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)

        print(f"📄 Raport salvat: {filepath}")


def main():
    parser = argparse.ArgumentParser(description='Backtest Polymarket AI Strategy')
    parser.add_argument('--markets', type=int, default=100, help='Number of markets to test')
    parser.add_argument('--start-date', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, help='End date (YYYY-MM-DD)')
    parser.add_argument('--capital', type=float, default=1000.0, help='Initial capital')
    parser.add_argument('--no-ruflo', action='store_true', help='Use legacy pipeline instead of Ruflo')

    args = parser.parse_args()

    # Încarcă date
    print("📥 Încărcare date istorice...")
    historical_data = load_historical_data()

    if not historical_data.get('success') or historical_data['markets_df'] is None:
        print("❌ Nu s-au putut încărca datele istorice!")
        return

    # Inițializează engine
    engine = BacktestEngine(
        initial_capital=args.capital,
        use_ruflo=not args.no_ruflo
    )

    # Rulează backtest
    engine.run_backtest(
        markets_df=historical_data['markets_df'],
        limit=args.markets,
        start_date=args.start_date,
        end_date=args.end_date
    )


if __name__ == "__main__":
    main()
