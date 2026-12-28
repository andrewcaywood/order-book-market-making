import json
from collections.abc import Iterable, Iterator
from datetime import datetime

from .models import Side
from .simulator import MarketEvent


def replay_matches(
    lines: Iterable[str],
    book: MarketEvent,
    product_id: str = "BTC-USD",
) -> Iterator[MarketEvent]:
    previous = book.timestamp
    for line in lines:
        if not line.strip():
            continue
        record = json.loads(line)
        if record.get("type") != "match" or record.get("product_id") != product_id:
            continue

        timestamp = datetime.fromisoformat(record["time"])
        if timestamp.utcoffset() is None or timestamp < previous:
            raise ValueError("Expected chronological, timezone-aware trades.")
        previous = timestamp

        maker = record["side"]
        if maker not in ("buy", "sell"):
            raise ValueError(f"Unknown maker side: {maker}")
        aggressor: Side = "sell" if maker == "buy" else "buy"
        size = float(record["size"])
        if size <= 0:
            raise ValueError("Trade size must be positive.")

        yield MarketEvent(
            timestamp=timestamp,
            best_bid=book.best_bid,
            best_ask=book.best_ask,
            trade_price=float(record["price"]),
            trade_quantity=size,
            aggressor_side=aggressor,
        )


# TODO: Replace the fixed book with the latest quote available at each trade.