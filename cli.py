#!/usr/bin/env python3
"""
Trading Bot CLI — Binance Futures Testnet (USDT-M)

Usage examples:
    # Market buy 0.01 BTC
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    # Limit sell 0.01 BTC at $70,000
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000

    # Stop-Market sell 0.01 BTC when price drops to $60,000
    python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 60000

    # Interactive mode (prompts for missing fields)
    python cli.py --interactive

API credentials can be supplied via:
    Environment variables : BINANCE_API_KEY, BINANCE_API_SECRET
    --api-key / --api-secret flags (not recommended for production)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Optional

from bot.client import BinanceClient, BinanceAPIError
from bot.orders import place_order
from bot.validators import ValidationError
from bot.logging_config import setup_logger

logger = setup_logger("trading_bot.cli")

# ─── ANSI colours ──────────────────────────────────────────────────────────────
GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"

LINE = "─" * 60


def _colour(text: str, code: str) -> str:
    """Apply ANSI colour only when stdout is a TTY."""
    if sys.stdout.isatty():
        return f"{code}{text}{RESET}"
    return text


def print_summary(symbol, side, order_type, quantity, price, stop_price):
    print()
    print(_colour(f"{BOLD}{'ORDER REQUEST':^60}", CYAN))
    print(_colour(LINE, CYAN))
    print(f"  Symbol      : {symbol}")
    print(f"  Side        : {_colour(side, GREEN if side == 'BUY' else RED)}")
    print(f"  Type        : {order_type}")
    print(f"  Quantity    : {quantity}")
    if price:
        print(f"  Price       : {price}")
    if stop_price:
        print(f"  Stop Price  : {stop_price}")
    print(_colour(LINE, CYAN))


def print_result(result: dict):
    print()
    print(_colour(f"{BOLD}{'ORDER RESPONSE':^60}", CYAN))
    print(_colour(LINE, CYAN))
    for key, value in result.items():
        if value not in (None, "", "0", "0.00000000"):
            label = key.ljust(14)
            print(f"  {label}: {value}")
    print(_colour(LINE, CYAN))
    status = result.get("status", "")
    if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        print(_colour(f"\n  ✓ Order placed successfully  (status: {status})\n", GREEN))
    else:
        print(_colour(f"\n  ⚠ Unexpected status: {status}\n", YELLOW))


def print_error(msg: str):
    print(_colour(f"\n  ✗ {msg}\n", RED), file=sys.stderr)


# ─── Interactive mode ──────────────────────────────────────────────────────────

def interactive_mode(client: BinanceClient):
    """Prompt user for all order fields with inline validation."""
    print(_colour(f"\n{BOLD}  Binance Futures Testnet — Interactive Order Entry{RESET}", CYAN))
    print(_colour(f"  {LINE}", CYAN))

    def prompt(label: str, default: Optional[str] = None) -> str:
        suffix = f" [{default}]" if default else ""
        val = input(f"  {label}{suffix}: ").strip()
        return val if val else (default or "")

    symbol = prompt("Symbol (e.g. BTCUSDT)").upper()
    side = prompt("Side (BUY/SELL)").upper()
    order_type = prompt("Order type (MARKET/LIMIT/STOP_MARKET)").upper()
    quantity = prompt("Quantity")
    price = None
    stop_price = None

    if order_type == "LIMIT":
        price = prompt("Limit price")
    elif order_type == "STOP_MARKET":
        stop_price = prompt("Stop price")

    _execute(client, symbol, side, order_type, quantity, price, stop_price)


# ─── Core execution ────────────────────────────────────────────────────────────

def _execute(client, symbol, side, order_type, quantity, price, stop_price):
    print_summary(symbol, side, order_type, quantity, price, stop_price)
    logger.info(
        "CLI order request | symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )
    try:
        result = place_order(
            client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
        print_result(result)
        logger.info("Order result: %s", json.dumps(result, default=str))

    except ValidationError as exc:
        logger.error("Validation error: %s", exc)
        print_error(f"Validation Error: {exc}")
        sys.exit(2)

    except BinanceAPIError as exc:
        logger.error("Binance API error: code=%s msg=%s", exc.code, exc.message)
        print_error(f"Binance API Error [{exc.code}]: {exc.message}")
        sys.exit(1)

    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        print_error(f"Unexpected error: {exc}")
        sys.exit(1)


# ─── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Credentials
    creds = parser.add_argument_group("API credentials")
    creds.add_argument("--api-key", default=os.getenv("BINANCE_API_KEY"), help="Binance API key (or set BINANCE_API_KEY env var)")
    creds.add_argument("--api-secret", default=os.getenv("BINANCE_API_SECRET"), help="Binance API secret (or set BINANCE_API_SECRET env var)")

    # Order fields
    order = parser.add_argument_group("Order parameters")
    order.add_argument("--symbol", help="Trading pair, e.g. BTCUSDT")
    order.add_argument("--side", choices=["BUY", "SELL"], type=str.upper, help="Order side")
    order.add_argument("--type", dest="order_type", choices=["MARKET", "LIMIT", "STOP_MARKET"], type=str.upper, help="Order type")
    order.add_argument("--quantity", help="Order quantity")
    order.add_argument("--price", help="Limit price (required for LIMIT orders)")
    order.add_argument("--stop-price", dest="stop_price", help="Stop price (required for STOP_MARKET orders)")
    order.add_argument("--tif", default="GTC", choices=["GTC", "IOC", "FOK"], help="Time in force for LIMIT orders (default: GTC)")

    # Modes
    parser.add_argument("--interactive", "-i", action="store_true", help="Launch interactive order entry mode")
    parser.add_argument("--json-output", action="store_true", help="Print order result as raw JSON")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    # Credentials check
    if not args.api_key or not args.api_secret:
        print_error(
            "API credentials not found.\n"
            "  Set environment variables BINANCE_API_KEY and BINANCE_API_SECRET,\n"
            "  or pass --api-key / --api-secret flags."
        )
        sys.exit(1)

    try:
        client = BinanceClient(api_key=args.api_key, api_secret=args.api_secret)
    except ValueError as exc:
        print_error(str(exc))
        sys.exit(1)

    # Connectivity check
    try:
        server_time = client.get_server_time()
        logger.debug("Binance server time: %d", server_time)
    except Exception as exc:
        print_error(f"Cannot connect to Binance Testnet: {exc}")
        sys.exit(1)

    if args.interactive:
        interactive_mode(client)
        return

    # Validate that required positional args are present
    missing = [
        name for name, val in [
            ("--symbol", args.symbol),
            ("--side", args.side),
            ("--type", args.order_type),
            ("--quantity", args.quantity),
        ] if not val
    ]
    if missing:
        print_error(f"Missing required arguments: {', '.join(missing)}")
        parser.print_help()
        sys.exit(2)

    _execute(
        client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )


if __name__ == "__main__":
    main()
