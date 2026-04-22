"""
Order placement logic — sits between the CLI and the raw BinanceClient.

Each public function validates inputs, calls the client, and returns
a structured result dict for the CLI to display.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceClient, BinanceAPIError
from bot.validators import (
    ValidationError,
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)
from bot.logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


def _format_result(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalise the Binance response into a predictable output shape."""
    return {
        "orderId": raw.get("orderId"),
        "symbol": raw.get("symbol"),
        "side": raw.get("side"),
        "type": raw.get("type"),
        "origQty": raw.get("origQty"),
        "executedQty": raw.get("executedQty"),
        "price": raw.get("price"),
        "avgPrice": raw.get("avgPrice"),
        "stopPrice": raw.get("stopPrice"),
        "status": raw.get("status"),
        "timeInForce": raw.get("timeInForce"),
        "clientOrderId": raw.get("clientOrderId"),
    }


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Any,
    price: Optional[Any] = None,
    stop_price: Optional[Any] = None,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """
    Validate inputs and place a MARKET, LIMIT, or STOP_MARKET order.

    Returns a normalised result dict.
    Raises ValidationError or BinanceAPIError on failure.
    """
    # --- Validation ---
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    qty: Decimal = validate_quantity(quantity)
    lmt_price: Optional[Decimal] = validate_price(price, order_type)
    stp_price: Optional[Decimal] = validate_stop_price(stop_price, order_type)

    # --- Build params ---
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": str(qty),
    }

    if order_type == "LIMIT":
        params["price"] = str(lmt_price)
        params["timeInForce"] = time_in_force

    if order_type == "STOP_MARKET":
        params["stopPrice"] = str(stp_price)

    logger.debug("Constructed order params: %s", params)

    # --- Place ---
    raw = client.new_order(**params)
    return _format_result(raw)


def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Any,
) -> Dict[str, Any]:
    return place_order(client, symbol, side, "MARKET", quantity)


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Any,
    price: Any,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    return place_order(
        client, symbol, side, "LIMIT", quantity, price=price, time_in_force=time_in_force
    )


def place_stop_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: Any,
    stop_price: Any,
) -> Dict[str, Any]:
    return place_order(
        client, symbol, side, "STOP_MARKET", quantity, stop_price=stop_price
    )
