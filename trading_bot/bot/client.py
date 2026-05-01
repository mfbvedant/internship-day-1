# bot/client.py
# Handles communication with the trading exchange API.
# Responsibilities:
#   - Authenticate and maintain a session with the exchange.
#   - Fetch real-time and historical market data (prices, order book, etc.).
#   - Submit, cancel, and query the status of orders.
#   - Manage WebSocket or REST connections with retry logic.
