import questionary
from decimal import Decimal
from bot.orders import place_order
from bot.validators import validate_order
from bot.client import BinanceClient
from bot.csv_logger import log_csv_event


def get_mark_price(client, symbol):
    """Fetch current mark price for symbol."""
    try:
        data = client.futures_mark_price(symbol=symbol)
        return float(data.get("markPrice", 0))
    except Exception as e:
        return None


def get_price_band_info(client, symbol):
    """Fetch price band constraints for symbol."""
    try:
        exchange_info = client.futures_exchange_info()
        for sym_info in exchange_info.get("symbols", []):
            if sym_info.get("symbol") == symbol:
                for f in sym_info.get("filters", []):
                    if f.get("filterType") == "PRICE_FILTER":
                        return {
                            "min_price": float(f.get("minPrice", 0)),
                            "max_price": float(f.get("maxPrice", 0)),
                            "tick_size": float(f.get("tickSize", 0)),
                        }
                    if f.get("filterType") == "PERCENT_PRICE":
                        mark = float(client.futures_mark_price(symbol=symbol).get("markPrice", 0))
                        multiplier_up = float(f.get("multiplierUp", 0))
                        multiplier_down = float(f.get("multiplierDown", 0))
                        return {
                            "mark_price": mark,
                            "min_allowed": mark * multiplier_down,
                            "max_allowed": mark * multiplier_up,
                        }
        return None
    except Exception as e:
        return None


def interactive_flow(client):
    """Interactive guided order placement flow."""
    print("\n" + "=" * 50)
    print("TRADING BOT - Interactive Order Placement")
    print("=" * 50)

    # Symbol selection
    print("\nStep 1: Select Symbol")
    symbol = questionary.text(
        "Enter symbol (e.g., BTCUSDT):",
        default="BTCUSDT",
        validate=lambda x: len(x) >= 5,
    ).ask()

    if symbol is None:
        print("Cancelled.")
        return

    symbol = symbol.strip().upper()

    # Check if symbol exists
    try:
        mark_price = get_mark_price(client, symbol)
        if mark_price is None:
            print(f"❌ Symbol {symbol} not found or mark price unavailable.")
            return
        print(f"✓ Current mark price: {mark_price}")
    except Exception as e:
        print(f"❌ Error fetching symbol info: {e}")
        return

    # Side selection
    print("\nStep 2: Select Side")
    side = questionary.select(
        "Buy or Sell?",
        choices=["BUY", "SELL"],
    ).ask()
    if side is None:
        print("Cancelled.")
        return

    # Order type selection
    print("\nStep 3: Select Order Type")
    order_type = questionary.select(
        "Order type:",
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
    ).ask()
    if order_type is None:
        print("Cancelled.")
        return

    # Quantity input
    print("\nStep 4: Enter Quantity")
    quantity_str = questionary.text(
        "Quantity:", validate=lambda x: x.replace(".", "", 1).isdigit() and float(x) > 0
    ).ask()
    if quantity_str is None:
        print("Cancelled.")
        return
    quantity = float(quantity_str)
    print(f"✓ Quantity: {quantity}")

    price = None
    stop_price = None

    # Price input for LIMIT/STOP_LIMIT
    if order_type in ["LIMIT", "STOP_LIMIT"]:
        print("\nStep 5: Price Information")
        band_info = get_price_band_info(client, symbol)
        if band_info:
            if "mark_price" in band_info:
                print(
                    f"  Mark price: {band_info['mark_price']}"
                )
                print(
                    f"  Allowed band: {band_info['min_allowed']:.2f} - {band_info['max_allowed']:.2f}"
                )
            else:
                print(
                    f"  Min price: {band_info['min_price']}, Max: {band_info['max_price']}"
                )

        price_str = questionary.text(
            "Price:",
            validate=lambda x: x.replace(".", "", 1).isdigit() and float(x) > 0,
        ).ask()
        if price_str is None:
            print("Cancelled.")
            return
        price = float(price_str)
        print(f"✓ Price: {price}")

    # Stop price for STOP_LIMIT
    if order_type == "STOP_LIMIT":
        print("\nStep 6: Stop Price")
        stop_price_str = questionary.text(
            "Stop price:",
            validate=lambda x: x.replace(".", "", 1).isdigit() and float(x) > 0,
        ).ask()
        if stop_price_str is None:
            print("Cancelled.")
            return
        stop_price = float(stop_price_str)
        print(f"✓ Stop price: {stop_price}")

    # Confirmation
    print("\n" + "-" * 50)
    print("Order Summary (Review before submission):")
    print("-" * 50)
    print(f"Symbol     : {symbol}")
    print(f"Side       : {side}")
    print(f"Order Type : {order_type}")
    print(f"Quantity   : {quantity}")
    if order_type in ["LIMIT", "STOP_LIMIT"]:
        print(f"Price      : {price}")
    if order_type == "STOP_LIMIT":
        print(f"Stop Price : {stop_price}")
    print("-" * 50)

    confirm = questionary.confirm("Submit order?", default=False).ask()
    if not confirm:
        print("Order cancelled.")
        return

    # Submit order
    try:
        validated = validate_order(symbol, side, order_type, quantity, price, stop_price)
        symbol, side, order_type, quantity, price, stop_price = validated

        response = place_order(
            client, symbol, side, order_type, quantity, price, stop_price
        )

        print("\n" + "=" * 50)
        print("✓ ORDER PLACED SUCCESSFULLY")
        print("=" * 50)
        order_id = response.get("orderId") or response.get("algoId")
        status = response.get("status") or response.get("algoStatus")
        print(f"Order ID   : {order_id}")
        print(f"Status     : {status}")
        executed = response.get("executedQty")
        if executed is not None:
            print(f"Executed   : {executed}")
        print("=" * 50 + "\n")

    except ValueError as e:
        print(f"❌ Validation error: {e}")
    except Exception as e:
        print(f"❌ Error placing order: {e}")
