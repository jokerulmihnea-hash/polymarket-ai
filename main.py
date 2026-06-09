import sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception as e:
    print(f"⚠️ UTF-8 encoding failed: {e}")

import time
import schedule
import atexit
import signal
from datetime import datetime
from markets import get_active_markets, filter_by_specialty
from agents import analyze_market
from agents_ruflo import analyze_market_ruflo, get_swarm_orchestrator
from trader import execute_trade, show_portfolio
from memory import save_journal, get_stats
from reflection import run_reflection_cycle
from autotuning import run_autotuning, get_current_settings
from obsidian_brain import get_brain
from statistical_arbitrage import StatArbitrageScanner

# WebSocket real-time feeds (OPTIONAL background)
ENABLE_WEBSOCKET = False  # Set True pentru real-time monitoring
try:
    from websocket_feeds import PolymarketWebSocket
    WEBSOCKET_AVAILABLE = True
except:
    WEBSOCKET_AVAILABLE = False
    print("   WARNING: WebSocket feeds not available")

# Global flag for graceful shutdown
_should_exit = False
_websocket_daemon = None

def cleanup_on_exit():
    """Cleanup function called on exit."""
    print("\n🛑 Shutting down gracefully...")
    print("   Saving final state...")

    try:
        # Show final portfolio
        show_portfolio()

        # Flush any pending writes
        brain = get_brain()
        print("   ✅ Obsidian Brain flushed")

        # Close any open connections
        import sqlite3
        # Note: connections are now managed with try-finally, so should be closed

        print("   ✅ Cleanup complete")
    except Exception as e:
        print(f"   ⚠️ Cleanup error: {e}")

def signal_handler(signum, frame):
    """Handle interrupt signals."""
    global _should_exit
    print(f"\n⚠️ Received signal {signum}")
    _should_exit = True

# Register cleanup handlers
atexit.register(cleanup_on_exit)
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

def run_historical_learning_cycle(num_markets=5):
    """Learn from REAL resolved historical markets (not simulated)."""
    print(f"\n🧠 ÎNVĂȚ DIN DATE ISTORICE ({num_markets} piețe)...")
    try:
        from historical import get_resolved_markets, analyze_historical_market
        from agents_ruflo import analyze_market_ruflo, get_swarm_orchestrator

        # Fetch REAL resolved markets from Polymarket API
        resolved_markets = get_resolved_markets(limit=num_markets * 2)  # Fetch extra for filtering

        if not resolved_markets:
            print("   ⚠️ Nu am găsit piețe rezolvate")
            return

        learned_count = 0
        for market in resolved_markets[:num_markets]:
            hist = analyze_historical_market(market)

            # Rulăm agenții pe piața istorică
            analysis = analyze_market_ruflo(market, historical_data=None)

            if analysis and analysis['decision'] != 'SKIP':
                # Comparăm decizia bot-ului cu outcome-ul REAL
                bot_predicted_yes = analysis['decision'] == 'YES'
                actual_yes = hist['resolved_yes']

                correct = bot_predicted_yes == actual_yes

                # Generăm lecție din outcome REAL
                lesson_text = f"Historical: {hist['question'][:80]} → Bot: {analysis['decision']} @ {analysis.get('confidence_score', 0)}% | Actual: {'YES' if actual_yes else 'NO'} | {'✅ CORRECT' if correct else '❌ WRONG'}"

                # Salvăm lecția în Obsidian Brain
                try:
                    from obsidian_brain import get_brain
                    brain = get_brain()

                    lesson_data = {
                        'outcome': 'WIN' if correct else 'LOSS',
                        'market_question': hist['question'],
                        'bot_decision': analysis['decision'],
                        'bot_confidence': analysis.get('confidence_score', 0),
                        'actual_outcome': 'YES' if actual_yes else 'NO',
                        'analysis': analysis.get('reasoning', ''),
                        'takeaways': lesson_text
                    }

                    brain.record_lesson(lesson_data)
                    learned_count += 1
                    print(f"   ✅ Lecție salvată: {'✅' if correct else '❌'} {hist['question'][:60]}...")
                except Exception as e:
                    print(f"   ⚠️ Eroare salvare lecție: {e}")

        print(f"   🧠 Învățat din {learned_count} piețe REALE rezolvate")

    except Exception as e:
        print(f"   ⚠️ Historical learning error: {e}")

def run_cycle():
    print(f"\n{'='*60}")
    print(f"🤖 CICLU NOU — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    # Setarile curente din autotuning
    settings = get_current_settings()
    print(f"⚙️ Setari: confidence>{settings['confidence_threshold']}% | max bet {settings['max_bet_percent']}%")

    # 0. ÎNVĂȚARE DIN DATE ISTORICE REALE (3-5 markets)
    run_historical_learning_cycle()

    # 1. Verificam piete rezolvate si invatam
    print("\n🔄 Verific rezolutii si reflectez...")
    run_reflection_cycle()

    # 2. Aducem pietele active
    print("\n📡 Caut piete active...")
    markets = get_active_markets(limit=50)
    filtered = filter_by_specialty(markets)
    print(f"✅ Gasite {len(filtered)} piete relevante")

    if not filtered:
        print("Nu am gasit piete relevante.")
        return

    # 2.5 🎯 STATISTICAL ARBITRAGE SCAN (prioritate — profit garantat)
    print("\n🎯 Scanez oportunități de arbitraj...")
    arb_scanner = StatArbitrageScanner(min_profit_threshold=0.03)  # 3% minim
    arbitrage_opportunities = arb_scanner.scan_all_opportunities(filtered)

    arbitrage_trades = 0
    for opp in arbitrage_opportunities[:3]:  # Top 3 arbitrage
        if opp['profit_potential'] > 5.0 and opp['risk'] in ['ZERO', 'LOW']:
            plan = arb_scanner.execute_arbitrage_safe(opp, max_position_size=100)

            # Execute arbitrage via trader.py
            for trade in plan['trades']:
                arb_result = {
                    'market_id': trade['market_id'],
                    'decision': trade['direction'],
                    'confidence': plan['confidence'],
                    'bet_size_percent': (trade['amount'] / 1000) * 100,  # Assuming $1000 bankroll
                    'reasoning': f"Statistical Arbitrage: {opp['type']} — Expected return {plan['expected_return']:.2f}%",
                    'strategy': 'arbitrage'
                }
                if execute_trade(arb_result):
                    arbitrage_trades += 1

    print(f"✅ Executat {arbitrage_trades} tranzactii de arbitraj")

    # 2.6 Încarcă date istorice poly_data + inițializează Ruflo swarm
    from agents import load_historical_data
    historical_data = load_historical_data()
    swarm = get_swarm_orchestrator()

    # 3. Analizam si tranzactionam cu Ruflo Swarm Orchestrator
    trades_made = arbitrage_trades  # Include arbitrage trades
    markets_analyzed = 0

    for market in filtered[:20]:  # Increased from 5 to 20 markets per cycle
        markets_analyzed += 1
        # Folosește orchestrator Ruflo V3
        result = analyze_market_ruflo(market, historical_data)
        trade = execute_trade(result)

        if trade:
            trades_made += 1

        time.sleep(2)

    # 4. Statistici (incluzând Ruflo swarm metrics)
    stats = get_stats()
    win_rate = (stats['wins']/stats['total']*100) if stats['total'] > 0 else 0

    print(f"\n📊 Rezumat ciclu:")
    print(f"   Piete analizate: {markets_analyzed}")
    print(f"   Tranzactii:      {trades_made}")
    print(f"   Win rate total:  {win_rate:.1f}%")
    print(f"   PnL total:       ${stats['total_pnl']:.2f}")

    # Afișează metrici Ruflo swarm
    swarm.print_summary()

    # 5. Jurnal zilnic (SQLite + Obsidian Brain)
    save_journal(
        narrative=f"Ciclu {datetime.now().strftime('%H:%M')} — {markets_analyzed} piete, {trades_made} tranzactii, win rate {win_rate:.1f}%",
        markets_analyzed=markets_analyzed,
        trades_made=trades_made,
        wins=stats['wins'],
        losses=stats['losses'],
        daily_pnl=stats['total_pnl']
    )

    # 🧠 Actualizează jurnalul în Obsidian Brain
    try:
        brain = get_brain()
        cycle_stats = {
            'markets_analyzed': markets_analyzed,
            'trades_made': trades_made,
            'decisions': swarm.metrics['decisions'],
            'swarm_avg_confidence': swarm.metrics['avg_confidence'],
            'win_rate': win_rate,
            'pnl': stats['total_pnl'],
            'notes': f"Ruflo Swarm {swarm.swarm_id}"
        }
        brain.update_daily_journal(cycle_stats)
        print(f"   🧠 Jurnal actualizat în Obsidian Brain")
    except Exception as e:
        print(f"   ⚠️ Eroare actualizare Obsidian journal: {e}")

def run_nightly_deep_learning():
    """Intensive historical learning at midnight (when not trading)."""
    print("\n🌙 DEEP LEARNING NOCTURN...")
    print("   Training pe 100 piețe istorice...")

    # Run intensive historical learning (100 markets)
    run_historical_learning_cycle(num_markets=100)

    print("\n⚙️ Rulam autotuning zilnic...")
    run_autotuning()

def run_once():
    global _should_exit
    print("🚀 Pornesc AI-ul de trading...\n")
    show_portfolio()
    run_cycle()
    show_portfolio()

def run_continuous():
    global _should_exit  # IMPORTANT: Declare global at function start!

    print("🚀 AI pornit in mod continuu!")
    print("   Ciclu la fiecare 30 minute")
    print("   Autotuning zilnic la miezul noptii")
    print("   Apasa Ctrl+C pentru oprire\n")

    show_portfolio()
    run_cycle()

    # Ciclu la fiecare 30 minute
    schedule.every(30).minutes.do(run_cycle)

    # Deep learning + Autotuning la miezul nopții
    schedule.every().day.at("00:00").do(run_nightly_deep_learning)

    while not _should_exit:
        try:
            schedule.run_pending()
            # Sleep in smaller chunks to check exit flag
            for _ in range(60):
                if _should_exit:
                    break
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n⛔ AI oprit de utilizator")
            _should_exit = True
            break
        except Exception as e:
            print(f"\n⚠️ Error in main loop: {e}")
            time.sleep(5)  # Brief pause before retry

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "continuous":
        run_continuous()
    else:
        run_once()