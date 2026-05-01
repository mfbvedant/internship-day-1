# 🤖 Trading Bot — Binance Futures Testnet CLI

A lightweight Python CLI tool for placing orders on the **Binance Futures Testnet**. It supports **MARKET** and **LIMIT** orders on USDT-M futures pairs, with full input validation, HMAC-SHA256 request signing, structured logging (console + rotating file), and clean error handling — all built on `requests` without any third-party Binance SDK.

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package initializer
│   ├── client.py            # Binance Futures Testnet API client (REST + HMAC signing)
│   ├── orders.py            # Order validation, placement, and formatting
│   ├── validators.py        # Input validation functions
│   └── logging_config.py    # Dual-output logging (console + rotating file)
├── logs/
│   ├── market_order.log     # Sample log: MARKET BUY order
│   └── limit_order.log      # Sample log: LIMIT SELL order
├── cli.py                   # CLI entry point (argparse)
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

---

## 🚀 Setup

### 1. Clone the repository

```bash
git clone <repo-url>
cd trading_bot
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set environment variables

Create a `.env` file in the project root (or export directly):

```bash
# .env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

Or export them in your shell:

```bash
# Windows (PowerShell)
$env:BINANCE_API_KEY = "your_testnet_api_key_here"
$env:BINANCE_API_SECRET = "your_testnet_api_secret_here"

# macOS / Linux
export BINANCE_API_KEY="your_testnet_api_key_here"
export BINANCE_API_SECRET="your_testnet_api_secret_here"
```

---

## 🔑 Getting Binance Futures Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com).
2. Log in with your **GitHub** account.
3. Click **API Key** in the bottom-left panel.
4. Copy your **API Key** and **Secret Key**.
5. Set them as environment variables (see above).

> **Note:** Testnet credentials are separate from your real Binance account. The testnet provides free test funds — no real money is involved.

---

## 💻 Usage

### Market Buy

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Limit Sell

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.5 --price 3800
```

### With explicit API key flags

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001 \
  --api-key "your_api_key" \
  --api-secret "your_api_secret"
```

### Full help

```bash
python cli.py --help
```

---

## 📋 CLI Arguments

| Argument       | Required | Description                                      |
|----------------|----------|--------------------------------------------------|
| `--symbol`     | ✅       | Trading pair (e.g. `BTCUSDT`, `ETHUSDT`)         |
| `--side`       | ✅       | `BUY` or `SELL` (case-insensitive)               |
| `--type`       | ✅       | `MARKET` or `LIMIT` (case-insensitive)           |
| `--quantity`   | ✅       | Positive float (number of contracts)             |
| `--price`      | LIMIT only | Limit price (required when `--type LIMIT`)     |
| `--api-key`    | ❌       | Override `BINANCE_API_KEY` env var               |
| `--api-secret` | ❌       | Override `BINANCE_API_SECRET` env var            |

---

## 📝 Logging

All activity is logged to **two destinations**:

| Destination              | Level   | Purpose                        |
|--------------------------|---------|--------------------------------|
| **Console** (stdout)     | `INFO`  | Clean, readable output         |
| **`trading_bot.log`**    | `DEBUG` | Full debug trace for diagnosis |

The log file uses a **RotatingFileHandler** — max **5 MB** per file with **3 backups** (`trading_bot.log.1`, `.2`, `.3`).

**Log format:**

```
2026-05-01 12:25:00 | INFO     | bot.orders | Submitting order to Binance …
```

---

## ⚠️ Assumptions

- **Testnet only** — the bot targets `https://testnet.binancefuture.com`. It does **not** connect to the live Binance API.
- **USDT-M Futures** — all symbols are assumed to be USDT-margined futures contracts (e.g. `BTCUSDT`, `ETHUSDT`).
- **Python 3.9+** — the code uses modern type hints and standard library features.
- **No third-party Binance SDK** — authentication and requests are handled directly via `requests` + HMAC-SHA256.
- **Two order types** — only `MARKET` and `LIMIT` are supported in this version.
- **LIMIT orders** default to `timeInForce=GTC` (Good Till Cancelled).

---

## 📄 License

This project is for educational / assessment purposes.
