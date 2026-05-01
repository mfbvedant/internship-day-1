# cli.py
# Command-line entry point for the Binance Futures Testnet trading bot.
# Usage examples:
#   python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
#   python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.5 --price 3800

import argparse
import sys

from bot.client import BinanceClient, BinanceAPIError, NetworkError
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order

logger = get_logger(__name__)


# ── Argument parsing ─────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001\n"
            "  python cli.py --symbol ETHUSDT --side SELL --type LIMIT  --quantity 0.5 --price 3800\n"
        ),
    )

    parser.add_argument(
        "--symbol",
        required=True,
        help="Trading pair symbol (e.g. BTCUSDT)",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT"],
        type=str.upper,
        dest="order_type",
        help="Order type: MARKET or LIMIT",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        type=float,
        help="Order quantity (positive number)",
    )
    parser.add_argument(
        "--price",
        type=float,
        default=None,
        help="Limit price (required for LIMIT orders)",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        dest="api_key",
        help="Binance API key (falls back to BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=None,
        dest="api_secret",
        help="Binance API secret (falls back to BINANCE_API_SECRET env var)",
    )
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        dest="base_url",
        help="Testnet base URL (default: Futures testnet)",
    )

    return parser


# ── Main ─────────────────────────────────────────────────────────────

def main() -> None:
    """Parse args, set up logging, place the order, handle errors."""
    parser = build_parser()
    args = parser.parse_args()

    # Early check: LIMIT orders must include --price
    if args.order_type == "LIMIT" and args.price is None:
        parser.error("--price is required when --type is LIMIT")

    # Initialise logging (file + console)
    setup_logging()
    logger.info("Trading bot started")
    logger.debug("CLI args: %s", vars(args))

    try:
        # Build the client
        client = BinanceClient(
            api_key=args.api_key,
            api_secret=args.api_secret,
            base_url=args.base_url,
        )

        # Place the order (validates → previews → sends → formats)
        result = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )

        logger.info("Order completed successfully — orderId=%s", result["orderId"])

    except ValueError as exc:
        # Validation failure
        logger.error("Validation error: %s", exc)
        print(f"\n[ERROR] Validation Error: {exc}")
        print("        Fix the input and try again.\n")
        sys.exit(1)

    except BinanceAPIError as exc:
        # Exchange rejected the request
        logger.error("API error: %s", exc)
        print(f"\n[ERROR] Binance API Error: {exc.message}")
        print(f"        Error code : {exc.code}")
        print(f"        HTTP status: {exc.status_code}")
        print("        Check trading_bot.log for full details.\n")
        sys.exit(1)

    except NetworkError as exc:
        # Connectivity / timeout
        logger.error("Network error: %s", exc)
        print(f"\n[ERROR] Network Error: {exc}")
        print("        Check your internet connection and try again.")
        print("        See trading_bot.log for details.\n")
        sys.exit(1)

    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        print("\n[!!] Interrupted. Exiting.")
        sys.exit(130)

    except Exception as exc:
        # Unexpected catch-all — still no raw traceback for the user
        logger.exception("Unexpected error: %s", exc)
        print(f"\n[ERROR] Unexpected Error: {exc}")
        print("        Check trading_bot.log for the full traceback.\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
