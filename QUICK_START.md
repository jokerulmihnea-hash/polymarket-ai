# 🚀 Quick Start Guide - Complete System

Get started în 5 minute!

---

## ✅ Prerequisites

```bash
# 1. Check Python version (3.10+)
python --version

# 2. Install dependencies (dacă nu sunt deja)
pip install openai anthropic groq python-dotenv requests polars xgboost py-clob-client websockets
```

---

## 🎯 3 Ways to Use the System

### 1. **Single Trading Cycle** (Test Mode)

```bash
# Rulează o singură analiză
python main.py

# Ce face:
# - Găsește piețe active
# - Analizează cu 6 agenți (including Order Book)
# - Intelligence gathering (World Monitor + BBC + Smart Money)
# - Decide: YES/NO/SKIP
# - Execută trade (paper trading default)
```

### 2. **Comprehensive Backtest** (Validation)

```bash
# Test pe 100 piețe istorice
python comprehensive_backtest.py --markets 100

# Ce face:
# - Încarcă 100 piețe rezolvate din poly_data
# - Analizează fiecare cu sistemul complet
# - Calculează win rate, P&L, ROI
# - Salvează raport în backtest_results.json
```

### 3. **Full Automation** (Production)

```bash
# Set & forget - automation completă
python full_automation.py --mode daemon --run-immediately

# Ce face:
# - Trading cycles: every 30 min
# - Reflection: daily at 14:00
# - Autotuning: daily at 00:00
# - Daily reports: at 23:00
# - Rulează continuu (Ctrl+C to stop)
```

---

## 📊 What Happens in a Trading Cycle

```
1. Market Discovery
   └─ Găsește piețe active în specialitățile noastre

2. External Intelligence (Phase 0)
   ├─ World Monitor (geopolitical events)
   └─ BBC News (breaking news)

3. Smart Money Intelligence (Phase 1)
   ├─ Twitter scraping (copy trading signals)
   └─ Reddit aggregation (community sentiment)

4. 6-Agent Analysis
   ├─ News Agent (Groq Llama 3.3 70B)
   ├─ Stats Agent (GPT-4o mini)
   ├─ Memory Agent (Claude Haiku + Monte Carlo)
   ├─ Order Book Agent (Official SDK) ← NEW!
   ├─ Devils Advocate (Groq Llama 3.3 70B)
   └─ Orchestrator (GPT-4o mini)

5. Decision Synthesis
   ├─ Priority 1: Copy trading signals
   ├─ Priority 2: Order book strong signals
   ├─ Priority 3: Multi-agent debate
   ├─ Priority 4: Smart money sentiment
   └─ Priority 5: Kelly Criterion validation

6. Risk Management (5 Layers)
   ├─ Drawdown protection
   ├─ Daily loss limit
   ├─ Consecutive loss limit
   ├─ Category exposure limits
   └─ Kelly Criterion safety

7. Trade Execution
   └─ Paper trading (default) or Real trading

8. Learning & Adaptation
   ├─ Save to Obsidian Brain
   ├─ Pattern mining
   └─ Reflection on resolved trades
```

---

## 🛠️ Configuration

### 1. Environment Variables (`.env`)

```bash
# AI Models (required)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GROQ_API_KEY=gsk_...

# External Intelligence (optional)
NVIDIA_API_KEY=nvapi-...      # For NVIDIA multi-agent debate
NEWSAPI_KEY=...                # For news aggregation

# Real Trading (optional - only if you want real trades)
POLYGON_PRIVATE_KEY=0x...
POLYGON_WALLET_ADDRESS=0x...
CHAINSTACK_NODE=https://...
```

### 2. Risk Settings (`trader.py`)

```python
PAPER_TRADING = True           # False = real money!
MAX_DRAWDOWN_PERCENT = 20      # Stop at -20%
DAILY_LOSS_LIMIT = 50          # Stop at -$50/day
MAX_CONSECUTIVE_LOSSES = 5     # Pause after 5 losses
```

### 3. Trading Cycle Frequency (`full_automation.py`)

```bash
# Every 30 minutes (default)
python full_automation.py --cycle-interval 30

# Every hour
python full_automation.py --cycle-interval 60

# Every 15 minutes (aggressive)
python full_automation.py --cycle-interval 15
```

---

## 📈 Expected Results

### First Run (Test Mode)
```
Found 5 active markets
Analyzing: Will Bitcoin reach $100,000 by 2026?
  
  6 Agents Working:
  ✅ News Agent: positive sentiment (75%)
  ✅ Stats Agent: probability 0.68 (72%)
  ✅ Memory Agent: proceed (80%)
  ✅ Order Book Agent: BUY signal (65%) ← NEW!
  ✅ Devils Advocate: risk_score 42 (SAFE)
  ✅ Orchestrator: YES (78% confidence)

  Decision: YES
  Confidence: 78%
  Bet Size: 5% ($50)
  Reasoning: Strong fundamentals + order book support

✅ Trade executed (paper)
```

### Backtest (100 markets)
```
Backtest Results:
- Total Markets: 100
- Trades Executed: 45
- Trades Skipped: 55
- Wins: 34
- Losses: 11
- Win Rate: 75.56%
- Total P&L: $234.50
- ROI: 5.21%
- Avg Confidence: 76.3%
```

### Full Automation (Daily Report)
```
Daily Report - 2026-05-13

Performance Stats:
- Total Trades: 12
- Wins: 9
- Losses: 3
- Win Rate: 75.00%
- Total P&L: $125.34

Today's Activities:
- Trading Cycles: 24 (every 30 min)
- Reflections: 1 (at 14:00)
- Autotuning: 1 (at 00:00)
- Errors: 0

Current Portfolio:
- 3 open positions
- $1,234.56 total value
```

---

## 🐛 Common Issues & Fixes

### Issue: "API key not found"
```bash
# Fix: Add to .env file
echo "OPENAI_API_KEY=your_key_here" >> .env
```

### Issue: "Order Book Agent not available"
```bash
# Fix: Install Official SDK
pip install py-clob-client
```

### Issue: "No markets found"
```bash
# Fix: Check specialty filters in markets.py
# Default specialties: crypto, politics, sports, tech
```

### Issue: "Unicode errors on Windows"
```bash
# Fix: Already handled in code
# If still occurs, use: sys.stdout.reconfigure(encoding='utf-8')
```

### Issue: "Backtest finds no resolved markets"
```bash
# Fix: Run poly_data sync first
python poly_data_sync/update_markets.py
```

---

## 📚 Documentation

| File | Purpose |
|------|---------|
| `CLAUDE.md` | Complete system architecture |
| `IMPLEMENTATION_COMPLETE.md` | All features summary |
| `COMPLETE_SYSTEM.md` | Final integration guide |
| `POLYMARKET_AGENTS_INTEGRATION.md` | Official SDK guide |
| `EXTERNAL_INTELLIGENCE_README.md` | External intel guide |
| `INTELLIGENCE_SUITE_README.md` | Intelligence suite guide |
| **`QUICK_START.md`** | **This file** |

---

## 🎯 Next Steps

1. **Run Test Cycle**
   ```bash
   python main.py
   ```

2. **Validate with Backtest**
   ```bash
   python comprehensive_backtest.py --markets 100
   ```

3. **Start Automation** (when confident)
   ```bash
   python full_automation.py --mode daemon
   ```

4. **Monitor & Learn**
   - Check daily reports
   - Review Obsidian Brain patterns
   - Adjust risk settings if needed

---

## ⚡ Pro Tips

- **Start with paper trading** - Set `PAPER_TRADING = True`
- **Backtest first** - Validate on 500+ markets before live
- **Monitor closely** - Check first 48h of automation
- **Start conservative** - Use default risk settings
- **Scale gradually** - Increase capital only after proven track record

---

**🚀 You're ready! Start with `python main.py` and see the system in action!**

**Status**: ✅ Production-Ready | 6 Agents | 11 Data Sources | 5 Risk Layers | Full Automation

**Need help?** Check `CLAUDE.md` for complete documentation.
