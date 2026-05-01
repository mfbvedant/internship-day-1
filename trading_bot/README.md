# Trading Bot -- Binance Testnet CLI

A lightweight Python CLI tool for placing orders on the **Binance Testnet**. It supports **MARKET** and **LIMIT** orders on USDT-M pairs, with full input validation, HMAC-SHA256 request signing, server-time synchronization, symbol precision lookup, structured logging (console + rotating file), and clean error handling -- all built on `requests` without any third-party Binance SDK.

---

## Project Structure

```
trading_bot/
  bot/
    __init__.py          # Package initializer
    client.py            # Binance Testnet API client (REST + HMAC signing)
    orders.py            # Order validation, placement, and formatting
    validators.py        # Input validation functions
    logging_config.py    # Dual-output logging (console + rotating file)
  logs/
    market_order.log     # Real log: MARKET BUY order (FILLED)
    limit_order.log      # Real log: LIMIT SELL order (NEW)
  cli.py                 # CLI entry point (argparse)
  requirements.txt       # Python dependencies
  README.md              # This file
```

---

## Setup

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

## Getting Binance Testnet Credentials

### Futures Testnet (default)
1. Go to https://testnet.binancefuture.com
2. Log in with your **GitHub** account.
3. Click **API Key** in the bottom-left panel.
4. Copy your **API Key** and **Secret Key**.

### Spot Testnet (alternative)
1. Go to https://testnet.binance.vision
2. Log in with your **GitHub** account.
3. Generate and copy API credentials.
4. Use `--base-url https://testnet.binance.vision` when running commands.

> **Note:** Testnet credentials are separate from your real Binance account. The testnet provides free test funds -- no real money is involved.

---

## Usage

### Market Buy (Futures Testnet -- default)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Market Buy (Spot Testnet)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --base-url https://testnet.binance.vision
```

### Limit Sell

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
```

### With explicit API key flags

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --api-key "your_api_key" --api-secret "your_api_secret"
```

### Full help

```bash
python cli.py --help
```

---

## CLI Arguments

| Argument       | Required   | Description                                    |
|----------------|------------|------------------------------------------------|
| `--symbol`     | Yes        | Trading pair (e.g. `BTCUSDT`, `ETHUSDT`)       |
| `--side`       | Yes        | `BUY` or `SELL` (case-insensitive)             |
| `--type`       | Yes        | `MARKET` or `LIMIT` (case-insensitive)         |
| `--quantity`   | Yes        | Positive float (number of contracts)           |
| `--price`      | LIMIT only | Limit price (required when `--type LIMIT`)     |
| `--api-key`    | No         | Override `BINANCE_API_KEY` env var             |
| `--api-secret` | No         | Override `BINANCE_API_SECRET` env var          |
| `--base-url`   | No         | Testnet URL (default: Futures testnet)         |

---

## Logging

All activity is logged to **two destinations**:

| Destination              | Level   | Purpose                        |
|--------------------------|---------|--------------------------------|
| **Console** (stdout)     | `INFO`  | Clean, readable output         |
| **`trading_bot.log`**    | `DEBUG` | Full debug trace for diagnosis |

The log file uses a **RotatingFileHandler** -- max **5 MB** per file with **3 backups** (`trading_bot.log.1`, `.2`, `.3`).

**Log format:**

```
2026-05-01 13:34:13 | INFO     | bot.orders | Submitting order to Binance ...
```

---

## Sample Output

### MARKET BUY (orderId: 11501784, status: FILLED)

```
+--------------------------------------------+
|            ORDER PREVIEW                   |
+--------------------------------------------+
|  Symbol      :  BTCUSDT                  |
|  Side        :  BUY                      |
|  Type        :  MARKET                   |
|  Quantity    :  0.001                    |
+--------------------------------------------+

+--------------------------------------------+
|          [OK] ORDER EXECUTED               |
+--------------------------------------------+
|  Order ID    :  11501784                 |
|  Status      :  FILLED                   |
|  Executed Qty:  0.00100000               |
+--------------------------------------------+
```

### LIMIT SELL (orderId: 11501839, status: NEW)

```
+--------------------------------------------+
|            ORDER PREVIEW                   |
+--------------------------------------------+
|  Symbol      :  BTCUSDT                  |
|  Side        :  SELL                     |
|  Type        :  LIMIT                    |
|  Quantity    :  0.001                    |
|  Price       :  95000.0                  |
|  TimeInForce :  GTC                      |
+--------------------------------------------+

+--------------------------------------------+
|          [OK] ORDER EXECUTED               |
+--------------------------------------------+
|  Order ID    :  11501839                 |
|  Status      :  NEW                      |
|  Executed Qty:  0.00000000               |
+--------------------------------------------+
```

---

## Assumptions

- **Testnet only** -- the bot defaults to `https://testnet.binancefuture.com` (Futures Testnet). It also supports `https://testnet.binance.vision` (Spot Testnet) via `--base-url`. It does **not** connect to the live Binance API.
- **USDT-M pairs** -- all symbols are assumed to be USDT-margined contracts (e.g. `BTCUSDT`, `ETHUSDT`).
- **Python 3.9+** -- the code uses modern type hints and standard library features.
- **No third-party Binance SDK** -- authentication and requests are handled directly via `requests` + HMAC-SHA256.
- **Two order types** -- only `MARKET` and `LIMIT` are supported in this version.
- **LIMIT orders** default to `timeInForce=GTC` (Good Till Cancelled).
- **Server time sync** -- the client syncs with Binance server time on startup to prevent timestamp-related rejections.
- **Symbol precision** -- quantity and price are automatically truncated to the correct decimal places fetched from `/exchangeInfo`.

---

## License

This project is for educational / assessment purposes.
