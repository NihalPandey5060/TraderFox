# Trading Bot CLI (Binance Futures Testnet)

Simple command-line tool to place Futures Testnet orders on Binance.

## Project Structure

- cli.py: CLI entry point and argument parsing
- bot/client.py: Binance API client setup
- bot/validators.py: Input validation
- bot/orders.py: Order placement call
- bot/logging_config.py: File logging setup

## Prerequisites

- Python 3.10+
- Binance Futures Testnet API key and secret

## Setup

1. Open a terminal in the project root.

2. Create and activate a virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

4. Create a local `.env` file from the template:

```powershell
Copy-Item .env.example .env
```

5. Open `.env` and add your Binance Futures Testnet credentials:

```text
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_secret
```

Alternative (session-only credentials in PowerShell):

```powershell
$env:BINANCE_API_KEY="your_testnet_api_key"
$env:BINANCE_API_SECRET="your_testnet_secret"
```

## Run

### Web UI (Streamlit)

```powershell
streamlit run streamlit_app.py
```

This launches a web-based interface in your browser where you can:
- Use an intuitive form-based interface with real-time price display
- See price bands and validation info before placing orders
- View recent order logs directly in the UI
- Monitor mark prices and exchange filters
- Place all order types with visual feedback

#### Web UI test examples

Example 1: MARKET order

- Symbol: BTCUSDT
- Side: BUY
- Order Type: MARKET
- Quantity: 0.001

Expected result: order executes immediately and shows order ID/status in the success message.

Example 2: LIMIT order

- Symbol: ETHUSDT
- Side: SELL
- Order Type: LIMIT
- Quantity: 0.01
- Price (USDT): 2500

Expected result: order is accepted and usually appears as NEW until market reaches your limit price.

#### Web UI screenshots

Order form (STOP_LIMIT example):

![Web UI order form](image%20copy.png)

Successful order response:

![Web UI order success](image%.png)

### Interactive Mode (Guided Menus & Prompts)

```powershell
python cli.py --interactive
```

This launches a guided interface where you can:
- Select symbol, side, and order type from menus
- See current mark price and allowed price bands
- Get real-time validation feedback
- Review order summary before submission

### Flag-Based Mode (Original)

#### Show CLI help

```powershell
python cli.py --help
```

#### Place a MARKET order

```powershell
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### Place a LIMIT order

```powershell
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

#### Place a STOP_LIMIT order

```powershell
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 79000 --stop-price 79100
```

Note: LIMIT orders must satisfy Binance Futures symbol filters (price bands, tick size, and min/max rules). If a LIMIT price is outside allowed bounds, Binance rejects the order.

## Assumptions

- This project targets Binance Futures Testnet (USDT-M), not Binance Mainnet.
- Valid Binance Futures Testnet API credentials are available in `.env` or shell environment variables.
- Internet access is available while placing orders.
- Symbol examples use `BTCUSDT`; other symbols depend on Testnet availability and exchange filters.
- This CLI focuses on order placement and validation, not position management or strategy automation.

## Validation Rules

- side must be BUY or SELL
- type must be MARKET, LIMIT, or STOP_LIMIT
- quantity must be greater than 0
- price is required for LIMIT orders
- price and stop-price are required for STOP_LIMIT orders

## Logs

Application logs are written to:

- bot.log
- order_events.csv (Excel/CSV-friendly event log)

`order_events.csv` includes request, response, and error rows with timestamp, order details, status/order id, and raw JSON payload.

Submission evidence requirement:

- Include at least one successful MARKET order log entry in `bot.log`.
- Include at least one successful LIMIT order log entry in `bot.log`.

## Common Errors

### Missing credentials

Error:

- ValueError: Missing credentials: set BINANCE_API_KEY and BINANCE_API_SECRET environment variables

Fix:

- Put BINANCE_API_KEY and BINANCE_API_SECRET in `.env`, or set them in your shell before running.

### API key format invalid (Binance code -2014)

Error:

- BinanceAPIException: APIError(code=-2014): API-key format invalid

Fix:

- Ensure you are using valid Binance Futures Testnet keys.
- Copy values exactly without extra spaces or quotes from other tools.

### VS Code import warning: Import "binance.client" could not be resolved

What it means:

- Pylance is checking imports against the Python interpreter selected in VS Code.
- If VS Code is using a different interpreter than your terminal environment, import warnings can appear even when terminal runs work.

How to fix in VS Code:

1. Open Command Palette and run: Python: Select Interpreter
2. Choose the interpreter from this project virtual env: .venv\Scripts\python.exe
3. If you do not have .venv yet, create it, activate it, and install requirements.
4. Reload window if warning remains.

Verification command:

```powershell
python -c "import binance; print('binance_ok')"
```
