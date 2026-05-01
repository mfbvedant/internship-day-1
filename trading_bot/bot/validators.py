# bot/validators.py
# Input validation for trading bot order parameters.
# Every function raises ``ValueError`` with a clear message on failure
# and returns the sanitised value on success.

from typing import Any, Dict, Optional

from bot.logging_config import get_logger

logger = get_logger(__name__)

# ── Allowed values ───────────────────────────────────────────────────
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}


# ── Individual validators ───────────────────────────────────────────

def validate_symbol(symbol: Any) -> str:
    """Validate and return an uppercase, non-empty trading symbol.

    >>> validate_symbol("btcusdt")
    'BTCUSDT'

    Raises:
        ValueError: If *symbol* is not a non-empty string.
    """
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError(
            f"Invalid symbol: expected a non-empty string, got {symbol!r}"
        )
    return symbol.strip().upper()


def validate_side(side: Any) -> str:
    """Validate order side and normalise to uppercase.

    Accepts case-insensitive ``"BUY"`` or ``"SELL"``.

    Raises:
        ValueError: If *side* is not BUY or SELL.
    """
    if not isinstance(side, str):
        raise ValueError(
            f"Invalid side: expected a string ('BUY' or 'SELL'), got {type(side).__name__}"
        )
    normalised = side.strip().upper()
    if normalised not in VALID_SIDES:
        raise ValueError(
            f"Invalid side: '{side}'. Must be one of {VALID_SIDES}"
        )
    return normalised


def validate_order_type(order_type: Any) -> str:
    """Validate order type and normalise to uppercase.

    Accepts case-insensitive ``"MARKET"`` or ``"LIMIT"``.

    Raises:
        ValueError: If *order_type* is not MARKET or LIMIT.
    """
    if not isinstance(order_type, str):
        raise ValueError(
            f"Invalid order_type: expected a string ('MARKET' or 'LIMIT'), "
            f"got {type(order_type).__name__}"
        )
    normalised = order_type.strip().upper()
    if normalised not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order_type: '{order_type}'. Must be one of {VALID_ORDER_TYPES}"
        )
    return normalised


def validate_quantity(quantity: Any) -> float:
    """Validate that *quantity* is a positive number.

    Raises:
        ValueError: If *quantity* is not a positive float / int.
    """
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid quantity: expected a positive number, got {quantity!r}"
        )
    if qty <= 0:
        raise ValueError(
            f"Invalid quantity: must be greater than zero, got {qty}"
        )
    return qty


def validate_price(price: Any, order_type: str) -> Optional[float]:
    """Validate *price* relative to the order type.

    * **LIMIT** orders: *price* is required and must be a positive number.
    * **MARKET** orders: *price* is ignored (returns ``None``).

    Args:
        price:      The price value to validate.
        order_type: Already-validated, uppercase order type.

    Raises:
        ValueError: If a LIMIT order has a missing / non-positive price.
    """
    if order_type == "MARKET":
        return None

    # LIMIT order — price is mandatory
    if price is None:
        raise ValueError("Price is required for LIMIT orders")

    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid price: expected a positive number, got {price!r}"
        )
    if p <= 0:
        raise ValueError(
            f"Invalid price: must be greater than zero, got {p}"
        )
    return p


# ── Master validator ─────────────────────────────────────────────────

def validate_all(
    symbol: Any,
    side: Any,
    order_type: Any,
    quantity: Any,
    price: Any = None,
) -> Dict[str, Any]:
    """Run every validator and return a clean dict of order parameters.

    Returns:
        A dict ready to be forwarded to :pyfunc:`bot.client.BinanceClient.place_order`::

            {
                "symbol":      "BTCUSDT",
                "side":        "BUY",
                "type":        "LIMIT",
                "quantity":    0.001,
                "price":       30000.0,   # omitted for MARKET
                "timeInForce": "GTC",     # included for LIMIT
            }

    Raises:
        ValueError: On the first validation failure encountered.
    """
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_qty = validate_quantity(quantity)
    clean_price = validate_price(price, clean_type)

    params: Dict[str, Any] = {
        "symbol": clean_symbol,
        "side": clean_side,
        "type": clean_type,
        "quantity": clean_qty,
    }

    if clean_type == "LIMIT":
        params["price"] = clean_price
        params["timeInForce"] = "GTC"

    logger.debug("Validated order params: %s", params)
    return params
