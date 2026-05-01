# bot/orders.py
# Defines order creation, management, and execution logic.
# Responsibilities:
#   - Build order payloads (market, limit, stop-loss, etc.).
#   - Track open orders and their lifecycle (pending → filled → cancelled).
#   - Implement order-placement strategies and position sizing.
