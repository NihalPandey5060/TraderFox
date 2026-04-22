import logging
from decimal import Decimal, InvalidOperation
from bot.csv_logger import log_csv_event


def _to_decimal(value):
    return Decimal(str(value))


def _is_step_aligned(value, step):
    if step == 0:
        return True
    remainder = (value % step).normalize()
    return remainder == 0


def _find_symbol_info(exchange_info, symbol):
    for item in exchange_info.get("symbols", []):
        if item.get("symbol") == symbol:
            return item
    return None


def _get_filter(symbol_info, filter_type):
    for item in symbol_info.get("filters", []):
        if item.get("filterType") == filter_type:
            return item
    return None


def _validate_exchange_rules(client, symbol, side, order_type, quantity, price, stop_price):
    exchange_info = client.futures_exchange_info()
    symbol_info = _find_symbol_info(exchange_info, symbol)
    if not symbol_info:
        raise ValueError(f"Symbol {symbol} is not available on Binance Futures")

    qty = _to_decimal(quantity)
    lot_filter = _get_filter(symbol_info, "LOT_SIZE")
    if lot_filter:
        min_qty = _to_decimal(lot_filter.get("minQty", "0"))
        max_qty = _to_decimal(lot_filter.get("maxQty", "0"))
        step_size = _to_decimal(lot_filter.get("stepSize", "0"))

        if qty < min_qty:
            raise ValueError(f"Quantity too low. Minimum is {min_qty}")
        if max_qty > 0 and qty > max_qty:
            raise ValueError(f"Quantity too high. Maximum is {max_qty}")
        if not _is_step_aligned(qty, step_size):
            raise ValueError(f"Quantity must align to step size {step_size}")

    if order_type not in ["LIMIT", "STOP_LIMIT"]:
        return

    if price is None:
        raise ValueError(f"Price required for {order_type} order")

    try:
        px = _to_decimal(price)
    except InvalidOperation as e:
        raise ValueError("Price must be numeric") from e

    price_filter = _get_filter(symbol_info, "PRICE_FILTER")
    if price_filter:
        min_price = _to_decimal(price_filter.get("minPrice", "0"))
        max_price = _to_decimal(price_filter.get("maxPrice", "0"))
        tick_size = _to_decimal(price_filter.get("tickSize", "0"))

        if px < min_price:
            raise ValueError(f"Price too low. Minimum is {min_price}")
        if max_price > 0 and px > max_price:
            raise ValueError(f"Price too high. Maximum is {max_price}")
        if not _is_step_aligned(px, tick_size):
            raise ValueError(f"Price must align to tick size {tick_size}")

    percent_filter = _get_filter(symbol_info, "PERCENT_PRICE")
    if percent_filter:
        mark_price = _to_decimal(client.futures_mark_price(symbol=symbol).get("markPrice"))
        multiplier_up = _to_decimal(percent_filter.get("multiplierUp", "0"))
        multiplier_down = _to_decimal(percent_filter.get("multiplierDown", "0"))

        if multiplier_up > 0 and multiplier_down > 0:
            min_allowed = mark_price * multiplier_down
            max_allowed = mark_price * multiplier_up
            if px < min_allowed:
                raise ValueError(
                    f"LIMIT price too low for current band ({min_allowed:.2f} - {max_allowed:.2f})"
                )
            if px > max_allowed:
                raise ValueError(
                    f"LIMIT price too high for current band ({min_allowed:.2f} - {max_allowed:.2f})"
                )

    if order_type == "STOP_LIMIT":
        if stop_price is None:
            raise ValueError("Stop price required for STOP_LIMIT order")
        try:
            stop_px = _to_decimal(stop_price)
        except InvalidOperation as e:
            raise ValueError("Stop price must be numeric") from e

        if price_filter:
            min_price = _to_decimal(price_filter.get("minPrice", "0"))
            max_price = _to_decimal(price_filter.get("maxPrice", "0"))
            tick_size = _to_decimal(price_filter.get("tickSize", "0"))

            if stop_px < min_price:
                raise ValueError(f"Stop price too low. Minimum is {min_price}")
            if max_price > 0 and stop_px > max_price:
                raise ValueError(f"Stop price too high. Maximum is {max_price}")
            if not _is_step_aligned(stop_px, tick_size):
                raise ValueError(f"Stop price must align to tick size {tick_size}")

    if side not in ["BUY", "SELL"]:
        raise ValueError("Side must be BUY or SELL")


def place_order(client, symbol, side, order_type, quantity, price=None, stop_price=None):
    try:
        _validate_exchange_rules(client, symbol, side, order_type, quantity, price, stop_price)

        api_order_type = "STOP" if order_type == "STOP_LIMIT" else order_type

        params = {
            "symbol": symbol,
            "side": side,
            "type": api_order_type,
            "quantity": quantity
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = "GTC"

        if order_type == "STOP_LIMIT":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = "GTC"

        logging.info("Order request: %s", params)
        log_csv_event(
            event_type="request",
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price if price is not None else "",
            stop_price=stop_price if stop_price is not None else "",
            payload=params,
        )
        response = client.futures_create_order(**params)

        logging.info("Order response: %s", response)
        response_status = response.get("status") or response.get("algoStatus")
        response_order_id = response.get("orderId") or response.get("algoId")
        log_csv_event(
            event_type="response",
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price if price is not None else "",
            stop_price=stop_price if stop_price is not None else "",
            status=response_status if response_status is not None else "",
            order_id=response_order_id if response_order_id is not None else "",
            payload=response,
        )
        return response

    except Exception as e:
        logging.error("Error placing order: %s", e, exc_info=True)
        log_csv_event(
            event_type="error",
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price if price is not None else "",
            stop_price=stop_price if stop_price is not None else "",
            error=str(e),
        )
        raise