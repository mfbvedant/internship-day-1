# bot/orders.py
# Order placement logic for the trading bot.
# Validates inputs, fetches symbol precision, rounds values,
# dispatches via BinanceClient, and returns a clean formatted result dict.

import math
from typing import Any, Dict, Optional

from bot.client import BinanceClient, BinanceAPIError, NetworkError
from bot.logging_config import get_logger
from bot.validators import validate_all

logger = get_logger(__name__)


# -- Helpers ------------------------------------------------------------------

def _truncate(value: float, precision: int) -> float:
    """Truncate (floor) a float to the given number of decimal places.

    Binance requires truncation, not rounding, to avoid exceeding limits.
    """
    factor = 10 ** precision
    return math.floor(value * factor) / factor


def _print_order_preview(params: Dict[str, Any]) -> None:
    """Print a human-readable summary of what we're about to send."""
    print("\n+--------------------------------------------+")
    print("|            ORDER PREVIEW                   |")
    print("+--------------------------------------------+")
    print(f"|  Symbol      :  {params['symbol']:<24} |")
    print(f"|  Side        :  {params['side']:<24} |")
    print(f"|  Type        :  {params['type']:<24} |")
    print(f"|  Quantity    :  {params['quantity']:<24} |")
    if params["type"] == "LIMIT":
        print(f"|  Price       :  {params['price']:<24} |")
        print(f"|  TimeInForce :  {params.get('timeInForce', 'GTC'):<24} |")
    print("+--------------------------------------------+\n")


def _print_order_result(result: Dict[str, Any]) -> None:
    """Print a formatted success block with all key fields."""
    print("\n+--------------------------------------------+")
    print("|          [OK] ORDER EXECUTED               |")
    print("+--------------------------------------------+")
    print(f"|  Order ID    :  {str(result['orderId']):<24} |")
    print(f"|  Symbol      :  {result['symbol']:<24} |")
    print(f"|  Side        :  {result['side']:<24} |")
    print(f"|  Type        :  {result['type']:<24} |")
    print(f"|  Status      :  {result['status']:<24} |")
    print(f"|  Executed Qty:  {str(result['executedQty']):<24} |")
    print(f"|  Avg Price   :  {str(result['avgPrice']):<24} |")
    print("+--------------------------------------------+\n")


def _format_response(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Extract and normalise the fields we care about from the API response."""
    return {
        "orderId":     raw.get("orderId"),
        "status":      raw.get("status", "UNKNOWN"),
        "executedQty": raw.get("executedQty", "0"),
        "avgPrice":    raw.get("avgPrice", "0"),
        "symbol":      raw.get("symbol"),
        "side":        raw.get("side"),
        "type":        raw.get("type"),
    }


# -- Public API ---------------------------------------------------------------

def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> Dict[str, Any]:
    """Validate, fetch precision, preview, send, and return a formatted result.

    Args:
        client:     An initialised :class:`BinanceClient` instance.
        symbol:     Trading pair, e.g. ``"BTCUSDT"``.
        side:       ``"BUY"`` or ``"SELL"`` (case-insensitive).
        order_type: ``"MARKET"`` or ``"LIMIT"`` (case-insensitive).
        quantity:   Positive number of contracts / coins.
        price:      Required for LIMIT orders; ignored for MARKET.

    Returns:
        A dict with keys: ``orderId``, ``status``, ``executedQty``,
        ``avgPrice``, ``symbol``, ``side``, ``type``.

    Raises:
        ValueError:       If any input fails validation.
        BinanceAPIError:  If the exchange rejects the order.
        NetworkError:     If the request cannot reach the exchange.
    """
    # -- 1. Validate ----------------------------------------------------------
    logger.info("Validating order parameters ...")
    try:
        params = validate_all(symbol, side, order_type, quantity, price)
    except ValueError as exc:
        logger.error("Validation failed: %s", exc)
        raise

    # -- 2. Fetch symbol precision and round values ---------------------------
    logger.info("Fetching symbol precision for %s ...", params["symbol"])
    try:
        qty_prec, price_prec, min_qty = client.get_symbol_precision(params["symbol"])
    except ValueError as exc:
        logger.error("Precision lookup failed: %s", exc)
        raise

    # Truncate quantity to exchange precision
    raw_qty = params["quantity"]
    params["quantity"] = _truncate(raw_qty, qty_prec)
    if params["quantity"] < min_qty:
        raise ValueError(
            f"Quantity {raw_qty} truncated to {params['quantity']} "
            f"is below minimum {min_qty} for {params['symbol']}"
        )
    logger.info(
        "Quantity adjusted: %s -> %s (precision=%d, minQty=%s)",
        raw_qty, params["quantity"], qty_prec, min_qty,
    )

    # Truncate price for LIMIT orders
    if params["type"] == "LIMIT" and params.get("price") is not None:
        raw_price = params["price"]
        params["price"] = _truncate(raw_price, price_prec)
        logger.info(
            "Price adjusted: %s -> %s (precision=%d)",
            raw_price, params["price"], price_prec,
        )

    # -- 3. Preview -----------------------------------------------------------
    logger.info(
        "Order preview -- %s %s %s qty=%s%s",
        params["side"],
        params["type"],
        params["symbol"],
        params["quantity"],
        f" @ {params['price']}" if params["type"] == "LIMIT" else "",
    )
    _print_order_preview(params)

    # -- 4. Send --------------------------------------------------------------
    logger.info("Submitting order to Binance ...")
    try:
        raw_response = client.place_order(**params)
    except BinanceAPIError as exc:
        logger.error(
            "Binance rejected the order: %s (code %d, HTTP %d)",
            exc.message, exc.code, exc.status_code,
        )
        raise
    except NetworkError as exc:
        logger.error("Network failure while placing order: %s", exc)
        raise

    # -- 5. Format & display --------------------------------------------------
    result = _format_response(raw_response)
    logger.info(
        "Order %s filled -- status=%s, executedQty=%s, avgPrice=%s",
        result["orderId"],
        result["status"],
        result["executedQty"],
        result["avgPrice"],
    )
    _print_order_result(result)

    return result
