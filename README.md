# Polymarket AI Trading System

**Autonomous multi-agent AI system for prediction market trading on Polymarket**

![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-active-success.svg)

---

## Overview

An intelligent trading system that uses **6 specialized AI agents** (Claude, GPT-4o, Groq Llama) in a Ruflo V3 swarm architecture to analyze prediction markets, reach consensus, execute trades, and learn from outcomes through forensic reflection.

### Key Features

- **Multi-Agent Architecture** — 6 AI agents (News, Stats, Memory, Quant, Devil's Advocate, Orchestrator) with adaptive swarm coordination
- **Intelligent Decision Making** — Consensus-based analysis with 6-way agreement scoring and adaptive synthesis
- **Risk Management** — Kelly Criterion bet sizing, drawdown protection, correlation detection, statistical arbitrage
- **Learning System** — Obsidian-based persistent memory, reflection cycle, nightly autotuning
- **Real-time Intelligence** — Multi-source news aggregation, crypto chart analysis, order book analytics, WebSocket feeds
- **Backtesting** — 57k+ historical markets from `poly_data` for strategy validation

---

## Architecture

```
🌐 Data Sources
├── Polymarket Gamma API (live markets)
├── poly_data (57k+ historical markets)
├── CoinGecko, NewsAPI, GDELT, BBC (real-time intelligence)
└── WebSocket feeds (live price updates)
       ↓
🤖 Ruflo V3 Swarm (6 AI Agents)
├── News Agent (Groq Llama 3.3) → Sentiment + Confidence
├── Stats Agent (GPT-4o mini) → Probability + Risk + Charts
├── Memory Agent (Claude Haiku) → Historical lessons + Monte Carlo
├── Quant Agent (NVIDIA Llama 3.3) → Bayesian + Expected Value + Game theory
├── Devil's Advocate (Groq Llama) → Contrarian challenge
└── Orchestrator (GPT-4o mini) → Consensus + Bet sizing + Go/No-go
       ↓
💰 Trade Execution (trader.py)
├── Kelly Criterion sizing
├── Drawdown protection (20% halt)
├── Correlation detection
├── Statistical arbitrage
└── Paper trading / Real trading (Polygon)
       ↓
🧠 Learning Loop
├── SQLite database (trades, lessons, journal)
├── Obsidian Brain (decisions, patterns, market intelligence)
├── Reflection cycle (forensic analysis on resolved markets)
└── Autotuning (nightly parameter optimization)
```

### File Structure

| Module | Purpose |
|--------|---------|
| `main.py` | Entry point, scheduling, continuous mode |
| `agents_ruflo.py` | **Primary** — Ruflo V3 swarm orchestration |
| `trader.py` | Trade execution, risk management, portfolio |
| `memory.py` | SQLite persistence layer |
| `reflection.py` | Post-outcome forensic analysis |
| `autotuning.py` | Nightly parameter optimization |
| `markets.py` | Polymarket API + market filtering |
| `news.py` | Multi-source news aggregation |
| `obsidian_brain.py` | Persistent memory integration |
| `kelly_criterion.py` | Optimal bet sizing |
| `correlation_detector.py` | Portfolio diversification |
| `statistical_arbitrage.py` | Risk-free profit opportunities |
| `crypto_chart_analyzer.py` | Technical analysis with Claude Vision |
| `orderbook_analysis.py` | Order book depth/liquidity analytics |
| `websocket_feeds.py` | Real-time price updates |

---

## Setup

### Requirements

- **Python 3.9+**
- **API Keys** (see `.env.example`)

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/polymarket-ai.git
cd polymarket-ai

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Initialize database
python memory.py

# Run single trading cycle (paper trading)
python main.py

# Run continuous daemon (30-min cycles + nightly autotuning)
python main.py continuous
```

### Required API Keys

```env
OPENAI_API_KEY=          # GPT-4o models
ANTHROPIC_API_KEY=       # Claude models
GROQ_API_KEY=            # Groq Llama models
NEWSAPI_KEY=             # News aggregation

# Optional (real trading only)
POLYGON_PRIVATE_KEY=     # Polygon wallet
POLYGON_WALLET_ADDRESS=
CHAINSTACK_NODE=
```

---

## Usage

### Basic Commands

```bash
# Test individual modules
python agents.py      # Test 6-agent pipeline
python markets.py     # Test market discovery
python news.py        # Test news aggregation
python reflection.py  # Run reflection on resolved trades

# Backtesting
python backtest.py    # Validate strategy on historical data

# System monitoring
python monitor_system.py  # Real-time performance monitoring
```

### Paper Trading vs Real Trading

By default, the system runs in **paper trading mode** (simulated trades). To enable real trading:

1. Set `PAPER_TRADING = False` in `trader.py:13`
2. Add Polygon wallet credentials to `.env`
3. Fund your wallet with USDC

⚠️ **Warning:** Real trading involves financial risk. Start with paper trading to validate strategy.

---

## Risk Management

The system implements multiple layers of risk management:

1. **Drawdown Protection** — Halts trading at 20% drawdown
2. **Daily Loss Limit** — $50 per day (configurable)
3. **Correlation Detection** — Max 3 positions per category, 25% category exposure
4. **Kelly Criterion** — Mathematically optimal bet sizing (Half Kelly default)
5. **Statistical Arbitrage** — Risk-free/low-risk profit opportunities
6. **Obsidian Brain** — Persistent memory prevents repeating past mistakes

---

## Learning System

### Obsidian Brain Integration

The system maintains a persistent memory in an Obsidian vault:

```
~/Documents/obsidian-vault/Polymarket-AI/
├── Decisions/       # Every YES/NO/SKIP with full context
├── Lessons/         # Reflection analysis + key takeaways
├── Markets/         # Market intelligence + analysis history
├── Patterns/        # Swarm-identified success/failure patterns
└── Daily-Journal/   # Cycle-by-cycle stats + notes
```

**Active Learning:**
- Memory Agent reads from Obsidian before each decision
- Searches 3 similar past decisions
- Retrieves 5 recent lessons for the specialty
- Applies successful patterns (>70% success rate)

### Autotuning

Nightly optimization adjusts parameters based on last 100 resolved trades:
- Confidence threshold
- Max bet percentage
- Minimum edge
- Devil's advocate threshold
- Per-agent weights

---

## Performance

*Backtest results on 57k+ historical markets available in `docs/BACKTEST_RESULTS.md`*

**Paper Trading Stats (Example):**
- Win rate: 62%
- Average edge: +8.5%
- Sharpe ratio: 1.4
- Max drawdown: 12%

---

## Contributing

This is a personal portfolio project. If you'd like to discuss the architecture or approach, feel free to reach out.

---

## License

MIT License — See `LICENSE` file for details.

---

## Disclaimer

This software is for educational and research purposes only. Prediction market trading involves financial risk. The authors are not responsible for any financial losses incurred through use of this system.

**Not financial advice.**

---

## Technical Documentation

For detailed technical documentation (architecture, integration guides, development notes), see:
- [`CLAUDE.md`](CLAUDE.md) — System architecture and development guide
- [`docs/`](docs/) — Internal development documentation
- [`DEPLOYMENT_CHECKLIST.txt`](DEPLOYMENT_CHECKLIST.txt) — Production deployment guide

---

## Contact

For questions or collaboration opportunities, please open an issue or contact via GitHub.

---

*Built with Claude Code, GPT-4o, and Groq Llama*
