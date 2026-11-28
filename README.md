# QuantCore AI Trading Terminal 📈⚡🤖

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Flask Framework](https://img.shields.io/badge/Framework-Flask%203.0-000000.svg)](https://flask.palletsprojects.com/)
[![Scikit-Learn](https://img.shields.io/badge/ML-Scikit--Learn-F7931E.svg)](https://scikit-learn.org/)
[![Plotly Charts](https://img.shields.io/badge/Charts-Plotly.js-3F4F75.svg)](https://plotly.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Device: Desktop & Mobile](https://img.shields.io/badge/Device-Desktop%20%26%20Mobile-10b981.svg)](#-mobile-phone--local-wi-fi-access)

An institutional-grade, locally running **AI Trading Terminal & Quantitative Multi-Horizon Prediction Engine** built for desktop and mobile devices. 

Simply enter a ticker, asset name, or paste a trading platform URL (**TradingView, Groww, Binance, Yahoo Finance**). QuantCore models the asset's historical candlesticks, calculates institutional indicators, runs local machine learning ensembles (**RandomForest + GradientBoosting**) to project **1-Day to 5-Day targets & maximum profitable upside**, generates **1,000-path stochastic Monte Carlo fan cones**, and analyzes **real-time internet financial sentiment**.

---

## 📸 QuantCore 4-Screen Architecture (Google Stitch FinTech Design)

The interface follows the dual-tone FinTech design language (clean light canvas `#f8fafc` + obsidian dark modules `#0f172a` + amber `#f59e0b` accents):

1. **`TERMINAL ANALYST`**:
   - Interactive multi-pane OHLCV Candlestick Chart (Plotly offline engine, EMA 9/21, SMA 50/200, Bollinger Bands, Volume, Support & Resistance).
   - Executive Asset Scorecard with real-time price, composite score (-100 to +100), statistical 5-day win probability, and max expected gain.
   - 5-Day Multi-Horizon Forward Projections (T+1 to T+5 targets, expected highs, and directional edge).
   - Actionable Trade Execution Ladder (Entry range, TP1 conservative swing, TP2 aggressive max upside, ATR-calibrated stop loss, and Risk/Reward ratio).
   - 15-Day Stochastic Monte Carlo Fan Chart (1,000 simulated Brownian paths with 10th to 90th percentile cones).
   - Real-time Internet News Sentiment feed with polarity scoring.

2. **`AI THESIS MEMO`**:
   - Full institutional investment memo ready for 1-click **PDF Export / Print**.
   - Executive investment rationale, structural bull catalysts, downside risk invalidation floors, and day-by-day forward narrative.

3. **`ASSET SCREENER`**:
   - Live multi-asset quant scanner covering 28 major assets across **US Tech & Growth, Indian Equities (NSE), Crypto Assets, and Commodities & Forex**.
   - Sortable columns: 24h change, algorithmic signal, composite score, win probability, and max profit potential.
   - 1-click `ANALYZE` buttons to immediately open full deep-dive diagnostics for any screened asset.

4. **`LOCAL CORE ENGINE`**:
   - Hardware telemetry tracking real-time CPU utilization, system RAM, storage, and model inference latency via `psutil`.
   - Active local model registry status (Regressors, Classifiers, Monte Carlo, FinNLP sentiment).
   - 1-click local cache purger and direct REST API verification links.
   - **Local Wi-Fi Mobile Connect Hub**: Displays dynamic QR code and LAN IP for mobile phone connectivity.

---

## 📱 Mobile Phone & Local Wi-Fi Access

QuantCore is engineered as a **Responsive Progressive Web App (PWA)**:

- **Native Mobile App Dock**: Bottom navigation bar with 1-tap switching between Terminal, Thesis, Screener, and Engine on iOS & Android.
- **Horizontal Swipeable Carousels**: 5-Day projection cards and quick-ticker chips swipe smoothly with native touch momentum.
- **Responsive Sticky Table**: In the screener, the asset ticker column remains frozen while scrolling financial indicators horizontally.
- **Touch-Optimized Charts**: Interactive pan and pinch-to-zoom on mobile viewports with auto-resizing on orientation change.
- **Instant Camera QR Connect**: Tap the `📱 MOBILE CONNECT` button in the header or in the Engine tab to scan the QR code with your phone camera!

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10 or higher
- Git

### 2. Installation
```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/QuantCore-AI-Terminal.git
cd QuantCore-AI-Terminal

# Install dependencies
pip install -r requirements.txt
```

### 3. Launching the Web Terminal

#### On Windows:
Simply double-click **`START_DASHBOARD.bat`** (or run `START_QUANTCORE_AI_TERMINAL.bat` on Desktop).

#### Via Terminal / Linux / macOS:
```bash
python app.py
```

Then open your browser:
- **Local PC Desktop**: [http://127.0.0.1:5000/](http://127.0.0.1:5000/)
- **Mobile Phone / Tablet (same Wi-Fi)**: `http://<YOUR_LOCAL_IP>:5000/` (printed in terminal on startup)

---

## 💻 Command-Line Interface (CLI)

For instant terminal reports without launching the browser:

```bash
# Analyze US Equities
python analyze.py NVDA

# Analyze Crypto
python analyze.py BTC-USD

# Analyze Indian NSE Stocks (Supports direct symbols or Groww URLs)
python analyze.py "https://groww.in/stocks/jagran-prakashan-ltd"

# Analyze Indian ETFs
python analyze.py "https://groww.in/etfs/tata-silver-exchange-traded-fund"

# Analyze Commodities & Forex
python analyze.py "GC=F"
python analyze.py "EURUSD=X"
```

---

## 🧠 Quantitative Machine Learning Architecture

| Model Pipeline | Implementation | Purpose |
| :--- | :--- | :--- |
| **Multi-Horizon Regressor** | `RandomForestRegressor` + `GradientBoostingRegressor` | Predicts Day 1 to Day 5 forward price targets and maximum achievable highs. |
| **Directional Win Probability** | `RandomForestClassifier` | Classifies historical momentum features into binary win/loss probability. |
| **Stochastic Simulation** | 1,000-Path Geometric Brownian Motion (NumPy vectorized) | Models future dispersion cones (10th, 25th, 50th, 75th, 90th percentiles). |
| **Internet Sentiment NLP** | Google News RSS + Financial Polarity Lexicon | Scrapes fresh headlines, evaluates sentiment ratio (+100 Bullish to -100 Bearish). |
| **Universal Platform Resolver** | Regular Expressions + Next.js `__NEXT_DATA__` JSON extraction | Resolves TradingView, Binance, Yahoo, and Groww NSE/BSE script codes seamlessly. |

---

## 📂 Project Directory Structure

```
├── app.py                     # Flask web server & REST API (0.0.0.0 LAN binding)
├── engine.py                  # Core analysis orchestrator & Plotly chart builder
├── data_loader.py             # Universal symbol, company name & URL parser
├── indicators.py              # Technical indicators (EMA, SMA, RSI, MACD, ATR, BB)
├── predictor.py               # Local ML ensemble regressors & Monte Carlo simulator
├── sentiment.py               # Real-time financial news scraper & lexicon scorer
├── screener.py                # Multi-threaded 28-asset live quantitative screener
├── system_monitor.py          # Real-time hardware telemetry monitor (CPU/RAM/Disk)
├── analyze.py                 # Fast command-line interface (CLI)
├── START_DASHBOARD.bat        # Windows 1-click dashboard launcher
├── RUN_CLI.bat                # Windows interactive CLI launcher
├── requirements.txt           # Python package dependencies
├── .gitignore                 # Standard clean Git ignore rules
├── templates/
│   └── index.html             # QuantCore AI Terminal SPA (Stitch 4-screen layout)
└── static/
    └── js/
        └── plotly.min.js      # 100% offline self-contained Plotly charting engine
```

---

## 🌐 REST API Reference

| Endpoint | Method | Parameters | Description |
| :--- | :--- | :--- | :--- |
| `/api/analyze` | `GET` | `q` (symbol/URL), `period` (`3mo`, `6mo`, `1y`, `2y`) | Full multi-horizon ML analysis, charts, indicators, and trade setup JSON. |
| `/api/screener` | `GET` | `category` (`all`, `us_tech`, `indian_nse`, `crypto`, `commodities`) | Live scanned metrics and signals across 28 assets. |
| `/api/system/status`| `GET` | None | Host CPU, RAM, Drive D storage, and model registry telemetry. |
| `/api/mobile-info` | `GET` | None | Local LAN IP, mobile access URL, and base64 QR code image. |
| `/api/cache/clear` | `POST` | None | Purges screener cache for instant fresh re-scanning. |

---

## 🛡️ Disclaimer

*QuantCore AI Terminal is an educational and analytical research software platform. The machine learning projections, Monte Carlo stochastic paths, and algorithmic signals are probabilistic estimations based on historical market data and technical momentum. They do not constitute formal financial advice. Always execute proper risk management and position sizing.*

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more information.
