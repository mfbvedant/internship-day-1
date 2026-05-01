# bot/validators.py
# Input validation and safety checks before order execution.
# Responsibilities:
#   - Validate order parameters (symbol, quantity, price bounds).
#   - Enforce risk limits (max position size, daily loss cap, etc.).
#   - Sanitize and verify API responses.
