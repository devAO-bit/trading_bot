# Binance Futures Testnet Trading Bot

A clean, production-style Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**. Built with a clear separation between the API client layer, order logic, input validation, and CLI interface.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic (MARKET, LIMIT, STOP_MARKET)
│   ├── validators.py      # Input validation with descriptive errors
│   └── logging_config.py  # Dual-output logger (file + console)
├── cli.py                 # CLI entry point (argparse + interactive mode)
├── logs/
│   ├── market_order.log   # Sample MARKET order log
│   └── limit_order.log    # Sample LIMIT order log
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Clone / unzip the project

```bash
cd trading_bot
```

### 2. Create a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate      # macOS/Linux
.venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get Binance Futures Testnet credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **"Generate HMAC_SHA256 Key"**
4. Save both the **API Key** and **Secret Key**

### 5. Set credentials as environment variables

```bash
# macOS / Linux
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_secret_key_here"

# Windows (Command Prompt)
set BINANCE_API_KEY=your_api_key_here
set BINANCE_API_SECRET=your_secret_key_here

# Windows (PowerShell)
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_secret_key_here"
```

Alternatively, pass credentials inline with `--api-key` / `--api-secret` flags (not recommended for production).

---

## How to Run

### Market Order — BUY 0.01 BTC

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Market Order — SELL 0.005 ETH

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.005
```

### Limit Order — SELL 0.01 BTC at $90,000

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 90000
```

### Limit Order — BUY 0.01 BTC at $75,000 (IOC)

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 75000 --tif IOC
```

### Stop-Market Order — SELL 0.01 BTC when price drops to $60,000

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 60000
```

### Interactive Mode (guided prompts)

```bash
python cli.py --interactive
```

### JSON Output (for scripting / piping)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --json-output
```

---

## CLI Reference

| Flag | Description | Required |
|------|-------------|----------|
| `--symbol` | Trading pair (e.g. `BTCUSDT`) | Yes |
| `--side` | `BUY` or `SELL` | Yes |
| `--type` | `MARKET`, `LIMIT`, or `STOP_MARKET` | Yes |
| `--quantity` | Order quantity | Yes |
| `--price` | Limit price — required for `LIMIT` orders | Conditional |
| `--stop-price` | Stop trigger price — required for `STOP_MARKET` | Conditional |
| `--tif` | Time-in-force: `GTC` (default), `IOC`, `FOK` | No |
| `--interactive` / `-i` | Launch interactive prompt mode | No |
| `--json-output` | Print raw JSON result | No |
| `--api-key` | API key (overrides env var) | If env not set |
| `--api-secret` | API secret (overrides env var) | If env not set |

---

## Logging

All API interactions are logged to `logs/trading_bot.log`:

- **Console** — `INFO` level and above (human-friendly order summaries)
- **File** — `DEBUG` level (full request params, raw responses, timestamps)

Example log output for a MARKET order:
```
2025-04-18 14:02:12 | INFO     | trading_bot.orders | Placing order → symbol=BTCUSDT side=BUY type=MARKET qty=0.01 price=N/A
2025-04-18 14:02:12 | INFO     | trading_bot.client | Order accepted → orderId=4257553987 status=FILLED executedQty=0.01 avgPrice=83412.10000
```

Sample log files for completed orders are included in `logs/`.

---

## Error Handling

The bot handles three classes of errors gracefully:

| Error type | Example | Exit code |
|-----------|---------|-----------|
| Validation | Missing price for LIMIT, negative quantity | `2` |
| Binance API | Invalid symbol, insufficient margin | `1` |
| Network | Connection timeout, DNS failure | `1` |

All errors are printed in red to stderr and written to the log file with full context.

---

## Assumptions

- The bot targets **Binance Futures Testnet (USDT-M)** only — `https://testnet.binancefuture.com`
- Hedge-mode is not supported; all orders use `positionSide=BOTH` (one-way mode)
- Quantity precision and lot-size filters are not enforced client-side — Binance will reject invalid values with a descriptive API error
- The `requests` library is the only runtime dependency (no `python-binance` required)
- Python 3.9+ is recommended (uses `from __future__ import annotations` for 3.9 compatibility)

---

## Bonus Feature

**STOP_MARKET orders** are supported as the third order type, allowing stop-loss automation without requiring a limit price.

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 60000
```
