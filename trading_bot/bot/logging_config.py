# bot/logging_config.py
# Centralized logging configuration for the trading bot.
# Provides dual-output logging: DEBUG-level to a rotating file,
# INFO-level to the console.

import logging
import os
from logging.handlers import RotatingFileHandler

# ── Constants ────────────────────────────────────────────────────────
LOG_FILE = "trading_bot.log"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
BACKUP_COUNT = 3


def setup_logging(log_dir: str = ".") -> None:
    """Configure the root logger with console and rotating-file handlers.

    Args:
        log_dir: Directory where ``trading_bot.log`` will be created.
                 Defaults to the current working directory.
    """
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, LOG_FILE)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)  # capture everything at root level

    # Avoid adding duplicate handlers on repeated calls
    if root_logger.handlers:
        return

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    # ── File handler (DEBUG – captures everything) ───────────────────
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=MAX_FILE_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # ── Console handler (INFO – clean output) ────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger that inherits the root configuration.

    Usage::

        from bot.logging_config import get_logger
        logger = get_logger(__name__)
        logger.info("Order placed successfully")

    Args:
        name: Typically ``__name__`` of the calling module.
    """
    return logging.getLogger(name)
