import re


def validate_order(symbol, side, order_type, quantity, price, stop_price=None):
    symbol = symbol.strip().upper()
    side = side.strip().upper()
    order_type = order_type.strip().upper()

    if not re.match(r"^[A-Z0-9]{5,20}$", symbol):
        raise ValueError("Symbol must be uppercase letters/numbers only, e.g., BTCUSDT")

    if side not in ["BUY", "SELL"]:
        raise ValueError("Side must be BUY or SELL")

    if order_type not in ["MARKET", "LIMIT", "STOP_LIMIT"]:
        raise ValueError("Order type must be MARKET, LIMIT, or STOP_LIMIT")

    if quantity <= 0:
        raise ValueError("Quantity must be positive")

    if order_type == "LIMIT":
        if price is None:
            raise ValueError("Price required for LIMIT order")
        if price <= 0:
            raise ValueError("Price must be positive for LIMIT order")

    if order_type == "STOP_LIMIT":
        if price is None:
            raise ValueError("Price required for STOP_LIMIT order")
        if stop_price is None:
            raise ValueError("Stop price required for STOP_LIMIT order")
        if price <= 0:
            raise ValueError("Price must be positive for STOP_LIMIT order")
        if stop_price <= 0:
            raise ValueError("Stop price must be positive for STOP_LIMIT order")

    return symbol, side, order_type, quantity, price, stop_price