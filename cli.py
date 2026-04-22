import argparse
import logging
import os
import sys
from dotenv import load_dotenv
from binance.exceptions import BinanceAPIException, BinanceRequestException
from bot.client import BinanceClient
from bot.orders import place_order
from bot.validators import validate_order
from bot.logging_config import setup_logging
from bot.interactive_cli import interactive_flow


def print_order_summary(symbol, side, order_type, quantity, price, stop_price):
    print("\nOrder Request Summary")
    print("-" * 24)
    print(f"Symbol     : {symbol}")
    print(f"Side       : {side}")
    print(f"Order Type : {order_type}")
    print(f"Quantity   : {quantity}")
    if order_type in ["LIMIT", "STOP_LIMIT"]:
        print(f"Price      : {price}")
    if order_type == "STOP_LIMIT":
        print(f"Stop Price : {stop_price}")


def print_order_response(response):
    print("\nOrder Response")
    print("-" * 24)
    order_id = response.get("orderId") or response.get("algoId")
    status = response.get("status") or response.get("algoStatus")
    executed_qty = response.get("executedQty")

    print(f"orderId     : {order_id}")
    print(f"status      : {status}")
    print(f"executedQty : {executed_qty}")
    avg_price = response.get("avgPrice")
    if avg_price is not None:
        print(f"avgPrice    : {avg_price}")


def main():
    load_dotenv()
    setup_logging()

    parser = argparse.ArgumentParser(
        description="Binance Futures Trading Bot CLI"
    )

    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="Launch interactive mode with guided menus and prompts",
    )
    parser.add_argument("--symbol", required=False)
    parser.add_argument("--side", required=False, choices=["BUY", "SELL"])
    parser.add_argument("--type", required=False, choices=["MARKET", "LIMIT", "STOP_LIMIT"])
    parser.add_argument("--quantity", type=float, required=False)
    parser.add_argument("--price", type=float)
    parser.add_argument("--stop-price", type=float)

    args = parser.parse_args()

    # Initialize Binance client
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print("Error: Missing credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables.")
        sys.exit(1)

    try:
        client = BinanceClient(api_key, api_secret).get_client()
    except Exception as e:
        print(f"Error: Failed to initialize Binance client: {e}")
        sys.exit(1)

    # Interactive mode
    if args.interactive:
        try:
            interactive_flow(client)
        except KeyboardInterrupt:
            print("\nInterrupted by user.")
            sys.exit(0)
        except Exception as e:
            logging.error("Interactive mode error: %s", e, exc_info=True)
            print(f"Error: {e}")
            sys.exit(1)
        return

    # Flag-based mode (original flow)
    if not all([args.symbol, args.side, args.type, args.quantity is not None]):
        parser.print_help()
        print("\nUse --interactive or -i for guided menu mode.")
        sys.exit(1)

    try:
        symbol, side, order_type, quantity, price, stop_price = validate_order(
            args.symbol, args.side, args.type, args.quantity, args.price, args.stop_price
        )

        print_order_summary(symbol, side, order_type, quantity, price, stop_price)

        response = place_order(
            client,
            symbol,
            side,
            order_type,
            quantity,
            price,
            stop_price,
        )

        print_order_response(response)
        print("\nResult: SUCCESS - order submitted to Binance Futures Testnet.")
    except ValueError as e:
        logging.error("Validation/config error: %s", e)
        print(f"\nResult: FAILED - {e}")
        sys.exit(1)
    except BinanceAPIException as e:
        logging.error("Binance API error: %s", e, exc_info=True)
        print(f"\nResult: FAILED - Binance API error: {e}")
        sys.exit(1)
    except BinanceRequestException as e:
        logging.error("Network/request error: %s", e, exc_info=True)
        print(f"\nResult: FAILED - network/request error: {e}")
        sys.exit(1)
    except Exception as e:
        logging.error("Unexpected error: %s", e, exc_info=True)
        print(f"\nResult: FAILED - unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()