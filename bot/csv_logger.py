import csv
import json
from datetime import datetime, timezone
from pathlib import Path


CSV_LOG_PATH = Path("order_events.csv")
CSV_HEADERS = [
    "timestamp_utc",
    "event_type",
    "symbol",
    "side",
    "order_type",
    "quantity",
    "price",
    "stop_price",
    "status",
    "order_id",
    "error",
    "payload_json",
]


def _ensure_csv_file():
    if CSV_LOG_PATH.exists():
        return

    with CSV_LOG_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()


def log_csv_event(
    event_type,
    symbol="",
    side="",
    order_type="",
    quantity="",
    price="",
    stop_price="",
    status="",
    order_id="",
    error="",
    payload=None,
):
    _ensure_csv_file()

    payload_json = ""
    if payload is not None:
        payload_json = json.dumps(payload, separators=(",", ":"), default=str)

    row = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
        "status": status,
        "order_id": order_id,
        "error": error,
        "payload_json": payload_json,
    }

    with CSV_LOG_PATH.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writerow(row)
