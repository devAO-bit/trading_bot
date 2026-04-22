"""
Low-level Binance Futures Testnet REST client.

Handles HMAC-SHA256 request signing, timestamping, and HTTP
communication. All API responses and errors are logged.
"""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"

logger = setup_logger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-200 response or an error payload."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class BinanceClient:
    """Thin wrapper around the Binance Futures REST API (testnet)."""

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (testnet: %s)", BASE_URL)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret, query.encode(), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        logger.debug(
            "HTTP %s %s → %d | body: %s",
            response.request.method,
            response.url,
            response.status_code,
            response.text[:500],
        )
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        if not response.ok:
            raise BinanceAPIError(response.status_code, response.text)

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds (unsigned endpoint)."""
        url = f"{BASE_URL}/fapi/v1/time"
        logger.debug("GET %s", url)
        resp = self._session.get(url, timeout=self.timeout)
        data = self._handle_response(resp)
        return data["serverTime"]

    def new_order(self, **params) -> Dict[str, Any]:
        """
        Place a new futures order.

        Required params: symbol, side, type, quantity
        Optional params: price (LIMIT), timeInForce (LIMIT), stopPrice (STOP_MARKET)
        """
        signed = self._sign(params)
        url = f"{BASE_URL}/fapi/v1/order"
        logger.info(
            "Placing order → symbol=%s side=%s type=%s qty=%s price=%s",
            params.get("symbol"),
            params.get("side"),
            params.get("type"),
            params.get("quantity"),
            params.get("price", "N/A"),
        )
        logger.debug("POST %s | params: %s", url, {k: v for k, v in signed.items() if k != "signature"})

        resp = self._session.post(url, data=signed, timeout=self.timeout)
        data = self._handle_response(resp)
        logger.info(
            "Order accepted → orderId=%s status=%s executedQty=%s avgPrice=%s",
            data.get("orderId"),
            data.get("status"),
            data.get("executedQty"),
            data.get("avgPrice", data.get("price", "N/A")),
        )
        return data

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query a single order by orderId."""
        params = self._sign({"symbol": symbol, "orderId": order_id})
        url = f"{BASE_URL}/fapi/v1/order"
        logger.debug("GET %s | params: %s", url, params)
        resp = self._session.get(url, params=params, timeout=self.timeout)
        return self._handle_response(resp)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        params = self._sign({"symbol": symbol, "orderId": order_id})
        url = f"{BASE_URL}/fapi/v1/order"
        logger.info("Cancelling orderId=%s symbol=%s", order_id, symbol)
        resp = self._session.delete(url, params=params, timeout=self.timeout)
        return self._handle_response(resp)

    def get_account(self) -> Dict[str, Any]:
        """Return futures account information."""
        params = self._sign({})
        url = f"{BASE_URL}/fapi/v2/account"
        resp = self._session.get(url, params=params, timeout=self.timeout)
        return self._handle_response(resp)
