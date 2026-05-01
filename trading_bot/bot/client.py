# bot/client.py
# Binance Futures Testnet API client.
# Handles authentication (HMAC-SHA256 signing), request dispatch,
# server-time sync, symbol precision lookup, and structured error handling
# -- all built on plain ``requests``.

import hashlib
import hmac
import math
import os
import time
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger(__name__)

# -- Constants ----------------------------------------------------------------
BASE_URL = "https://testnet.binancefuture.com"
SPOT_TESTNET_URL = "https://testnet.binance.vision"
RECV_WINDOW = 5000  # ms tolerance for timestamp drift


# -- Custom Exceptions --------------------------------------------------------
class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-success response."""

    def __init__(self, status_code: int, code: int, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(
            f"Binance API error {code} (HTTP {status_code}): {message}"
        )


class NetworkError(Exception):
    """Raised when a request fails due to connectivity / timeout issues."""

    def __init__(self, message: str, original: Optional[Exception] = None) -> None:
        self.original = original
        super().__init__(f"Network error: {message}")


# -- Client -------------------------------------------------------------------
class BinanceClient:
    """Lightweight wrapper around the Binance Futures Testnet REST API.

    Args:
        api_key:    API key. Falls back to ``BINANCE_API_KEY`` env var.
        api_secret: API secret. Falls back to ``BINANCE_API_SECRET`` env var.
        base_url:   Override the default testnet URL if needed.
        timeout:    Request timeout in seconds (default 10).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        base_url: str = BASE_URL,
        timeout: int = 10,
    ) -> None:
        self.api_key = api_key or os.getenv("BINANCE_API_KEY", "")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET", "")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._time_offset: int = 0  # ms difference: server - local

        # Auto-detect API prefix: /fapi/v1 for Futures, /api/v3 for Spot
        if "binancefuture" in self.base_url:
            self._api_prefix = "/fapi/v1"
        else:
            self._api_prefix = "/api/v3"
        logger.info("Using API prefix: %s", self._api_prefix)

        if not self.api_key or not self.api_secret:
            logger.warning(
                "API credentials missing -- authenticated endpoints will fail. "
                "Set BINANCE_API_KEY / BINANCE_API_SECRET or pass them directly."
            )

        self._session = requests.Session()
        self._session.headers.update({
            "X-MBX-APIKEY": self.api_key,
        })

        # Sync clock on init so signed requests use accurate timestamps
        self._sync_time()

    # -- Time sync ------------------------------------------------------------

    def _sync_time(self) -> None:
        """Calculate offset between local clock and Binance server clock."""
        try:
            server_time = self.get_server_time()["serverTime"]
            local_time = int(time.time() * 1000)
            self._time_offset = server_time - local_time
            logger.info(
                "Clock synced -- offset=%dms (server ahead)" if self._time_offset >= 0
                else "Clock synced -- offset=%dms (server behind)",
                self._time_offset,
            )
        except Exception as exc:
            logger.warning("Clock sync failed, using local time: %s", exc)
            self._time_offset = 0

    def _server_timestamp(self) -> int:
        """Return current timestamp adjusted to Binance server clock."""
        return int(time.time() * 1000) + self._time_offset

    # -- Signing --------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add ``timestamp``, ``recvWindow``, and HMAC-SHA256 ``signature``."""
        params["timestamp"] = self._server_timestamp()
        params["recvWindow"] = RECV_WINDOW
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # -- HTTP helpers ---------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Any:
        """Send an HTTP request and return the parsed JSON response.

        Args:
            method:  HTTP verb (``GET``, ``POST``, ``DELETE``).
            path:    API path, e.g. ``/fapi/v1/order``.
            params:  Query / body parameters.
            signed:  If ``True``, attach HMAC-SHA256 signature.

        Returns:
            Parsed JSON response body.

        Raises:
            BinanceAPIError: on 4xx / 5xx with a Binance error payload.
            NetworkError:    on connection / timeout failures.
        """
        url = f"{self.base_url}{path}"
        params = dict(params or {})

        if signed:
            params = self._sign(params)

        logger.debug("-> %s %s | params=%s", method, url, params)

        try:
            response = self._session.request(
                method,
                url,
                params=params,
                timeout=self.timeout,
            )
        except requests.exceptions.ConnectionError as exc:
            raise NetworkError(f"Connection failed for {url}", original=exc)
        except requests.exceptions.Timeout as exc:
            raise NetworkError(f"Request timed out for {url}", original=exc)
        except requests.exceptions.RequestException as exc:
            raise NetworkError(str(exc), original=exc)

        logger.debug("<- %s %s | status=%d", method, url, response.status_code)

        # Binance always returns JSON, even on errors
        try:
            data = response.json()
        except ValueError:
            raise BinanceAPIError(
                status_code=response.status_code,
                code=-1,
                message=f"Non-JSON response: {response.text[:200]}",
            )

        if response.status_code >= 400:
            raise BinanceAPIError(
                status_code=response.status_code,
                code=data.get("code", -1),
                message=data.get("msg", "Unknown error"),
            )

        return data

    # -- Public endpoints (no signature) --------------------------------------

    def get_server_time(self) -> Dict[str, Any]:
        """Return the exchange server time."""
        data = self._request("GET", f"{self._api_prefix}/time")
        logger.info("Server time: %s", data.get("serverTime"))
        return data

    def get_exchange_info(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Fetch exchange trading rules and symbol information.

        Args:
            symbol: If provided, only return info for this symbol
                    (e.g. ``BTCUSDT``).
        """
        params: Dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol.upper()
        data = self._request("GET", f"{self._api_prefix}/exchangeInfo", params=params)
        logger.info(
            "Exchange info fetched -- %d symbol(s)",
            len(data.get("symbols", [])),
        )
        return data

    def get_symbol_precision(self, symbol: str) -> Tuple[int, int, float]:
        """Fetch quantity precision, price precision, and min qty for a symbol.

        Returns:
            (quantity_precision, price_precision, min_qty)

        Raises:
            ValueError: If the symbol is not found on the exchange.
        """
        symbol = symbol.upper()
        info = self.get_exchange_info(symbol)

        for s in info.get("symbols", []):
            if s["symbol"] == symbol:
                # Futures uses quantityPrecision; Spot uses LOT_SIZE stepSize
                qty_precision = s.get("quantityPrecision", None)
                price_precision = s.get("pricePrecision", None)

                # Spot testnet: derive precision from filters
                if qty_precision is None or price_precision is None:
                    for f in s.get("filters", []):
                        if f.get("filterType") == "LOT_SIZE" and qty_precision is None:
                            step = f.get("stepSize", "0.001")
                            qty_precision = max(0, len(step.rstrip('0').split('.')[-1]))
                        if f.get("filterType") == "PRICE_FILTER" and price_precision is None:
                            tick = f.get("tickSize", "0.01")
                            price_precision = max(0, len(tick.rstrip('0').split('.')[-1]))
                    qty_precision = qty_precision or 3
                    price_precision = price_precision or 2

                # Extract min quantity from LOT_SIZE filter if available
                min_qty = 0.001  # safe default
                for f in s.get("filters", []):
                    if f.get("filterType") == "LOT_SIZE":
                        min_qty = float(f.get("minQty", min_qty))
                        break

                logger.info(
                    "Symbol %s precision -- qty=%d, price=%d, minQty=%s",
                    symbol, qty_precision, price_precision, min_qty,
                )
                return qty_precision, price_precision, min_qty

        raise ValueError(f"Symbol '{symbol}' not found on exchange")

    # -- Signed endpoints -----------------------------------------------------

    def place_order(self, **params: Any) -> Dict[str, Any]:
        """Place a new order on Binance Futures Testnet.

        All Binance order parameters are forwarded as-is.  At minimum
        you'll typically pass ``symbol``, ``side``, ``type``, and
        ``quantity`` (plus ``price`` / ``timeInForce`` for LIMIT orders).

        Example::

            client.place_order(
                symbol="BTCUSDT",
                side="BUY",
                type="LIMIT",
                quantity=0.001,
                price=30000,
                timeInForce="GTC",
            )
        """
        logger.info("Placing order: %s", params)
        data = self._request("POST", f"{self._api_prefix}/order", params=params, signed=True)
        logger.info(
            "Order placed -- orderId=%s, status=%s",
            data.get("orderId"),
            data.get("status"),
        )
        return data

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query the status of an existing order.

        Args:
            symbol:   Trading pair, e.g. ``BTCUSDT``.
            order_id: Numeric order ID returned by :meth:`place_order`.
        """
        params = {"symbol": symbol.upper(), "orderId": order_id}
        data = self._request("GET", f"{self._api_prefix}/order", params=params, signed=True)
        logger.info(
            "Order %s status: %s",
            order_id,
            data.get("status"),
        )
        return data
