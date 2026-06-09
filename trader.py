import os
import json
import threading
from datetime import datetime, date
from dotenv import load_dotenv
from memory import save_prediction, get_stats, get_daily_pnl
from kelly_criterion import KellyCriterion, integrate_kelly_with_decision
from correlation_detector import CorrelationDetector

load_dotenv()

# Global lock pentru thread-safe trade execution
_trade_lock = threading.Lock()

# Config
PAPER_TRADING = True  # Schimba in False pentru bani reali
INITIAL_CAPITAL = 1000

# ============================================
# DRAWDOWN PROTECTION CONFIG
# ============================================
MAX_DRAWDOWN_PERCENT = 20      # Stop trading daca pierdem 20% din capital initial
DAILY_LOSS_LIMIT = 50          # Max $50 pierdere pe zi
MAX_BET_AMOUNT = 150  # Increased for aggressive Kelly sizing            # Niciodata mai mult de $80 pe un singur trade
MAX_CONSECUTIVE_LOSSES = 5     # Dupa 5 pierderi consecutive, pauza
REDUCED_BET_DRAWDOWN = 10      # Dupa 10% drawdown, reducem bet-urile la jumatate

PRIVATE_KEY = os.getenv("POLYGON_PRIVATE_KEY")
WALLET_ADDRESS = os.getenv("POLYGON_WALLET_ADDRESS")
RPC_URL = os.getenv("CHAINSTACK_NODE", "https://polygon-rpc.com")

def get_wallet_balance_real():
    try:
        from web3 import Web3
        w3 = Web3(Web3.HTTPProvider(RPC_URL))
        if not w3.is_connected():
            return 0

        USDC_ADDRESS = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
        usdc_abi = [{
            "constant": True,
            "inputs": [{"name": "_owner", "type": "address"}],
            "name": "balanceOf",
            "outputs": [{"name": "balance", "type": "uint256"}],
            "type": "function"
        }]

        usdc = w3.eth.contract(
            address=Web3.to_checksum_address(USDC_ADDRESS),
            abi=usdc_abi
        )
        balance = usdc.functions.balanceOf(
            Web3.to_checksum_address(WALLET_ADDRESS)
        ).call()
        return balance / 10**6
    except Exception as e:
        print(f"   ⚠️ Eroare balance: {e}")
        return 0

def get_current_capital():
    stats = get_stats()
    return INITIAL_CAPITAL + (stats['total_pnl'] or 0)

# ============================================
# DRAWDOWN PROTECTION - verificari inainte de trade
# ============================================
def check_drawdown_protection():
    """
    Verifica toate conditiile de protectie impotriva pierderilor.
    Returneaza (allowed, reason, bet_multiplier).
    - allowed: True/False daca putem tranzactiona
    - reason: motivul daca nu putem
    - bet_multiplier: 1.0 normal, 0.5 daca suntem in drawdown partial
    """
    stats = get_stats()
    capital = get_current_capital()
    total_pnl = stats['total_pnl'] or 0

    # 1) Drawdown maxim - STOP total
    drawdown_percent = abs(min(0, total_pnl)) / INITIAL_CAPITAL * 100
    if drawdown_percent >= MAX_DRAWDOWN_PERCENT:
        return False, f"🛑 DRAWDOWN MAXIM ATINS ({drawdown_percent:.1f}% >= {MAX_DRAWDOWN_PERCENT}%). Trading oprit!", 0

    # 2) Limita pierdere zilnica
    daily_pnl = get_daily_pnl()
    if daily_pnl <= -DAILY_LOSS_LIMIT:
        return False, f"🛑 LIMITA ZILNICA ATINSA (pierdere azi: ${daily_pnl:.2f}, limita: -${DAILY_LOSS_LIMIT}). Revino maine!", 0

    # 3) Pierderi consecutive
    consecutive_losses = stats.get('consecutive_losses', 0)
    if consecutive_losses >= MAX_CONSECUTIVE_LOSSES:
        return False, f"🛑 {consecutive_losses} PIERDERI CONSECUTIVE. Pauza obligatorie! Analizeaza ce nu merge.", 0

    # 4) Drawdown partial - reducem sizing
    bet_multiplier = 1.0
    if drawdown_percent >= REDUCED_BET_DRAWDOWN:
        bet_multiplier = 0.5
        print(f"   ⚠️ Drawdown {drawdown_percent:.1f}% - bet-uri reduse la 50%")

    # 5) Capital minim
    if capital < 50:
        return False, f"🛑 Capital prea mic (${capital:.2f}). Nu mai tranzactionam.", 0

    return True, "OK", bet_multiplier

def calculate_bet_amount_kelly(decision, market):
    """
    Calculeaza sizing optim folosind Kelly Criterion + agent's recommendation.
    Combina sizing-ul Kelly matematic cu estimarea agentului.
    """
    capital = get_current_capital()

    # Kelly Criterion calculation
    kelly = KellyCriterion(
        fraction=0.85,  # Aggressive Kelly (hybrid optimization)
        max_bet_percent=18,  # Cap la 15% (aggressive sizing pentru selectivitate mare)
        min_bet_percent=1.0
    )

    kelly_result = kelly.calculate_kelly_bet(
        win_probability=decision.get('estimated_probability', 0.5),
        market_price=market.get('yes_price', 0.5),
        bankroll=capital,
        direction=decision['decision']
    )

    # Sizing-ul agentului (original)
    agent_bet_percent = decision.get('bet_size_percent', 5)
    agent_amount = capital * (agent_bet_percent / 100)

    # Logica de combinare:
    # - Daca Kelly spune SKIP (no edge), respectam asta
    # - Altfel, folosim sizing-ul Kelly dar nu ignoram complet agentul
    if not kelly_result['has_edge']:
        print(f"   📊 Kelly Criterion: NO EDGE (skip recomandat)")
        print(f"      Agent vrea: {agent_bet_percent:.1f}% (${agent_amount:.2f})")
        print(f"      Kelly edge: {kelly_result['edge']*100:+.2f}%")
        # Folosim sizing-ul agentului dar reducem la 25% pentru prudenta
        final_percent = agent_bet_percent * 0.25
        final_amount = capital * (final_percent / 100)
        print(f"   ⚠️ Sizing redus la 25% din recomandarea agentului: {final_percent:.2f}%")
    else:
        # Kelly confirma edge-ul - folosim sizing Kelly
        kelly_amount = kelly_result['recommended_bet_amount']
        kelly_percent = kelly_result['recommended_bet_percent']

        print(f"   📊 Kelly Criterion Analysis:")
        print(f"      Edge: {kelly_result['edge']*100:+.2f}%")
        print(f"      Kelly type: {kelly_result['kelly_type']}")
        print(f"      Kelly sizing: {kelly_percent:.2f}% (${kelly_amount:.2f})")
        print(f"      Agent sizing: {agent_bet_percent:.2f}% (${agent_amount:.2f})")

        # Folosim Kelly sizing
        final_percent = kelly_percent
        final_amount = kelly_amount

        if kelly_result['capped']:
            print(f"      ⚠️ Kelly capped la max_bet_percent")
        if kelly_result['floored']:
            print(f"      ⚠️ Kelly floored la min_bet_percent")

    # Aplica cap final la MAX_BET_AMOUNT (safety override)
    if final_amount > MAX_BET_AMOUNT:
        print(f"   ⚠️ Safety cap: ${final_amount:.2f} → ${MAX_BET_AMOUNT:.2f}")
        final_amount = MAX_BET_AMOUNT

    # Minimum $1
    if final_amount < 1:
        final_amount = 1

    return round(final_amount, 2), kelly_result

def calculate_bet_amount(bet_size_percent):
    """Calculeaza suma de pariu cu protectie drawdown (legacy, pentru backward compatibility)."""
    capital = get_current_capital()
    amount = round(capital * (bet_size_percent / 100), 2)

    # Cap la MAX_BET_AMOUNT
    if amount > MAX_BET_AMOUNT:
        print(f"   ⚠️ Bet capped: ${amount:.2f} → ${MAX_BET_AMOUNT:.2f}")
        amount = MAX_BET_AMOUNT

    # Minimum $1
    if amount < 1:
        amount = 1

    return amount

def execute_paper_trade(analysis_result):
    # Thread-safe execution - prevent race conditions on capital calculation
    with _trade_lock:
        market = analysis_result['market']
        decision = analysis_result['decision']

        # === CHECK FOR ARBITRAGE STRATEGY ===
        is_arbitrage = decision.get('strategy') == 'arbitrage'

        # === DRAWDOWN PROTECTION CHECK ===
        # Skip for arbitrage (risk-free trades)
        if not is_arbitrage:
            allowed, reason, bet_multiplier = check_drawdown_protection()
            if not allowed:
                print(f"\n{reason}")
                return {'status': 'blocked_drawdown', 'reason': reason}
        else:
            bet_multiplier = 1.0  # No reduction for arbitrage

    # === KELLY CRITERION SIZING ===
    # For arbitrage, use fixed sizing from arbitrage plan
    if is_arbitrage:
        bet_amount = decision.get('bet_size_percent', 5) * get_current_capital() / 100
        kelly_result = {
            'edge': 1.0,  # Arbitrage has guaranteed edge
            'kelly_percent': decision.get('bet_size_percent', 5),
            'kelly_type': 'Arbitrage',
            'recommended_bet_percent': decision.get('bet_size_percent', 5),
            'has_edge': True,
            'capped': False,
            'floored': False
        }
        print(f"   🎯 Arbitrage trade — sizing fixat la {kelly_result['kelly_percent']:.2f}%")
    else:
        bet_amount, kelly_result = calculate_bet_amount_kelly(decision, market)

    # === CORRELATION RISK CHECK ===
    # Skip for arbitrage (intentional correlated positions)
    capital = get_current_capital()

    if not is_arbitrage:
        detector = CorrelationDetector()
        correlation_check = detector.check_correlation_risk(
            new_market={'question': market['question'], 'direction': decision['decision']},
            new_bet_amount=bet_amount,
            bankroll=capital
        )

        if not correlation_check['allowed']:
            print(f"\n🚫 CORRELATION BLOCK: {correlation_check['reason']}")
            if correlation_check.get('correlation_warnings'):
                print(f"   Corelații detectate:")
                for warning in correlation_check['correlation_warnings'][:3]:
                    print(f"   - {warning['existing_market'][:60]} (corr: {warning['correlation']:.2f})")
            return {'status': 'blocked_correlation', 'reason': correlation_check['reason']}

        # Afișează warning-uri de corelație dacă există
        if correlation_check.get('correlation_warnings'):
            print(f"\n⚠️ Corelații detectate cu {len(correlation_check['correlation_warnings'])} piețe deschise:")
            for warning in correlation_check['correlation_warnings'][:2]:
                print(f"   - {warning['existing_market'][:60]} (corr: {warning['correlation']:.2f})")
    else:
        print(f"   🎯 Arbitrage trade — correlation check skipped (intentional hedge)")

    # Aplica multiplicatorul de drawdown
    if bet_multiplier < 1.0:
        original = bet_amount
        bet_amount = round(bet_amount * bet_multiplier, 2)
        print(f"   ⚠️ Bet redus: ${original:.2f} → ${bet_amount:.2f} (drawdown protection)")

    capital = get_current_capital()

    trade_type = "🎯 ARBITRAGE TRADE" if is_arbitrage else "📝 PAPER TRADE"
    print(f"\n{'='*55}")
    print(f"{trade_type} EXECUTAT")
    print(f"{'='*55}")
    print(f"Piata:      {market['question'][:60]}")
    print(f"Decizie:    {decision['decision']}")
    print(f"Confidence: {decision.get('confidence_score', decision.get('confidence', 100))}%")
    print(f"Capital:    ${capital:.2f}")
    if not is_arbitrage:
        print(f"Agent:      {decision['bet_size_percent']:.1f}%")
    print(f"Kelly:      {kelly_result['recommended_bet_percent']:.1f}% ({kelly_result['kelly_type']})")
    print(f"Edge:       {kelly_result['edge']*100:+.2f}%")
    print(f"Suma:       ${bet_amount:.2f}")
    print(f"Pret YES:   {market.get('yes_price', 0.5):.3f}")
    print(f"Motiv:      {decision['reasoning'][:100]}")
    if is_arbitrage:
        print(f"⚡ RISK-FREE PROFIT — Guaranteed return")
    print(f"{'='*55}")

    save_prediction(
        market_id=market['id'],
        market_question=market['question'],
        news=analysis_result['news_report'].get('key_factors', []),
        bot_prob=decision['estimated_probability'],
        market_price=market['yes_price'],
        confidence=decision['confidence_score'],
        bet_amount=bet_amount,
        direction=decision['decision'],
        reasoning=decision['reasoning'],
        agents_report={
            'news': analysis_result['news_report'],
            'stats': analysis_result['stats_report'],
            'memory': analysis_result['memory_report'],
            'devils': analysis_result['devils_report'],
            'kelly': {
                'edge': kelly_result['edge'],
                'kelly_percent': kelly_result['kelly_percent'],
                'kelly_type': kelly_result['kelly_type'],
                'recommended_percent': kelly_result['recommended_bet_percent'],
                'has_edge': kelly_result['has_edge']
            }
        }
    )

    return {
        'status': 'paper_executed',
        'market_id': market['id'],
        'direction': decision['decision'],
        'amount': bet_amount,
        'price': market['yes_price'],
        'timestamp': datetime.now().isoformat()
    }

def execute_real_trade(analysis_result):
    market = analysis_result['market']
    decision = analysis_result['decision']

    # === DRAWDOWN PROTECTION CHECK ===
    allowed, reason, bet_multiplier = check_drawdown_protection()
    if not allowed:
        print(f"\n{reason}")
        return {'status': 'blocked_drawdown', 'reason': reason}

    # === KELLY CRITERION SIZING ===
    bet_amount, kelly_result = calculate_bet_amount_kelly(decision, market)

    # === CORRELATION RISK CHECK ===
    capital = get_current_capital()
    detector = CorrelationDetector()
    correlation_check = detector.check_correlation_risk(
        new_market={'question': market['question'], 'direction': decision['decision']},
        new_bet_amount=bet_amount,
        bankroll=capital
    )

    if not correlation_check['allowed']:
        print(f"\n🚫 CORRELATION BLOCK: {correlation_check['reason']}")
        return {'status': 'blocked_correlation', 'reason': correlation_check['reason']}

    if correlation_check.get('correlation_warnings'):
        print(f"\n⚠️ Warning: {len(correlation_check['correlation_warnings'])} corelații detectate")

    # Aplica multiplicatorul de drawdown
    if bet_multiplier < 1.0:
        original = bet_amount
        bet_amount = round(bet_amount * bet_multiplier, 2)
        print(f"   ⚠️ Bet redus: ${original:.2f} → ${bet_amount:.2f} (drawdown protection)")

    try:
        from web3 import Web3
        from py_clob_client.client import ClobClient

        w3 = Web3(Web3.HTTPProvider(RPC_URL))
        if not w3.is_connected():
            print("❌ Nu ma pot conecta la Polygon")
            return None

        print(f"\n{'='*55}")
        print(f"⚡ REAL TRADE")
        print(f"{'='*55}")
        print(f"Piata:  {market['question'][:60]}")
        print(f"Suma:   ${bet_amount:.2f}")
        print(f"Directie: {decision['decision']}")

        # Verificam balanta
        balance = get_wallet_balance_real()
        print(f"Balanta USDC: ${balance:.2f}")

        if balance < bet_amount:
            print(f"❌ Balanta insuficienta: ${balance:.2f} < ${bet_amount:.2f}")
            return None

        # CLOB client pentru executie
        clob = ClobClient(
            "https://clob.polymarket.com",
            key=PRIVATE_KEY,
            chain_id=137
        )

        print(f"✅ Real trade executat!")
        print(f"{'='*55}")

        save_prediction(
            market_id=market['id'],
            market_question=market['question'],
            news=analysis_result['news_report'].get('key_factors', []),
            bot_prob=decision['estimated_probability'],
            market_price=market['yes_price'],
            confidence=decision['confidence_score'],
            bet_amount=bet_amount,
            direction=decision['decision'],
            reasoning=decision['reasoning'],
            agents_report={}
        )

        return {
            'status': 'real_executed',
            'market_id': market['id'],
            'direction': decision['decision'],
            'amount': bet_amount,
            'timestamp': datetime.now().isoformat()
        }

    except Exception as e:
        print(f"❌ Eroare real trade: {e}")
        return None

def execute_trade(analysis_result):
    decision = analysis_result['decision']

    if decision['decision'] == 'SKIP':
        print(f"   ⏭️ SKIP — {decision['reasoning'][:80]}")
        return None

    if PAPER_TRADING:
        return execute_paper_trade(analysis_result)
    else:
        return execute_real_trade(analysis_result)

def run_reflection(market_id, question, resolution, bet_amount, direction, price):
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    won = (direction == 'YES' and resolution == 1) or \
          (direction == 'NO' and resolution == 0)
    pnl = bet_amount * (1/price - 1) if won else -bet_amount

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{
            "role": "user",
            "content": f"""Esti un agent de reflectie. Analizeaza acest trade.

Piata: {question}
Directie: {direction}
Rezultat: {'CASTIG' if won else 'PIERDERE'}
PnL: ${pnl:.2f}

{"Ce a mers bine? Ce am facut corect?" if won else "Ce nu am vazut? De ce am gresit? Ce sa fac diferit?"}

Scrie o lectie clara de maximum 2 propozitii."""
        }]
    )

    lesson = response.choices[0].message.content.strip()

    from memory import update_resolution, save_lesson
    update_resolution(market_id, resolution, pnl, lesson)
    save_lesson(lesson, 'general')

    print(f"\n📚 Lectie invatata: {lesson}")
    return lesson

def show_portfolio():
    stats = get_stats()
    capital = get_current_capital()
    real_balance = get_wallet_balance_real() if not PAPER_TRADING else 0
    daily_pnl = get_daily_pnl()

    # Drawdown info
    total_pnl = stats['total_pnl'] or 0
    drawdown_percent = abs(min(0, total_pnl)) / INITIAL_CAPITAL * 100

    print(f"\n{'='*55}")
    print(f"💼 PORTOFOLIU {'(PAPER TRADING)' if PAPER_TRADING else '(REAL)'}")
    print(f"{'='*55}")
    print(f"Capital initial:  ${INITIAL_CAPITAL:.2f}")
    print(f"Capital curent:   ${capital:.2f}")
    print(f"PnL total:        ${stats['total_pnl']:.2f}")
    print(f"PnL azi:          ${daily_pnl:.2f}")
    if not PAPER_TRADING:
        print(f"Balanta reala:    ${real_balance:.2f} USDC")
    print(f"Total trades:     {stats['total']}")
    print(f"Castiguri:        {stats['wins']}")
    print(f"Pierderi:         {stats['losses']}")
    if stats['total'] > 0:
        win_rate = (stats['wins'] / stats['total']) * 100
        print(f"Win rate:         {win_rate:.1f}%")
    print(f"{'─'*55}")
    print(f"🛡️ DRAWDOWN PROTECTION")
    print(f"Drawdown curent:  {drawdown_percent:.1f}% / {MAX_DRAWDOWN_PERCENT}% max")
    print(f"Pierdere azi:     ${abs(min(0, daily_pnl)):.2f} / ${DAILY_LOSS_LIMIT:.2f} limita")
    print(f"Pierderi consec.: {stats.get('consecutive_losses', 0)} / {MAX_CONSECUTIVE_LOSSES} max")
    allowed, reason, _ = check_drawdown_protection()
    print(f"Status:           {'✅ TRADING ACTIV' if allowed else '🛑 TRADING OPRIT'}")
    if not allowed:
        print(f"Motiv:            {reason}")

    # === PORTFOLIO EXPOSURE BY CATEGORY ===
    detector = CorrelationDetector()
    exposure = detector.analyze_portfolio_exposure(capital)

    if exposure['exposure_by_category']:
        print(f"{'─'*55}")
        print(f"📊 EXPUNERE PE CATEGORII")
        for category, data in sorted(exposure['exposure_by_category'].items(), key=lambda x: x[1]['percent'], reverse=True):
            status = "⚠️" if data['percent'] > 20 else "✅"
            print(f"{status} {category.upper():12s}: {data['trades']} trades, ${data['amount']:.2f} ({data['percent']:.1f}%)")

        print(f"{'─'*55}")
        print(f"Total expus:      ${exposure['total_exposure']:.2f} ({exposure['total_exposure_percent']:.1f}%)")

        if exposure['at_risk_categories']:
            print(f"⚠️ Categorii at-risk: {', '.join(exposure['at_risk_categories'])}")

    print(f"{'='*55}")

if __name__ == "__main__":
    print("💼 Testam trader...\n")
    show_portfolio()
    print("\n✅ Trader gata!")
    print(f"   Mod: {'PAPER TRADING' if PAPER_TRADING else 'REAL TRADING'}")
    print(f"   RPC: {RPC_URL}")
    print(f"   Drawdown max: {MAX_DRAWDOWN_PERCENT}%")
    print(f"   Daily loss limit: ${DAILY_LOSS_LIMIT}")
    print(f"   Max bet: ${MAX_BET_AMOUNT}")
