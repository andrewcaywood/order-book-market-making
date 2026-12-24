import json
from collections.abc import Iterable, Iterator
from datetime import datetime

from .l2_replay import BookSnapshot, BookUpdate, Level, replay_top_of_book
from .simulator import MarketEvent


def replay_coinbase_l2(
    lines: Iterable[str],
    product_id: str = "BTC-USD",
) -> Iterator[MarketEvent]:
    """Replay one Coinbase Exchange book from a JSONL recording."""
    records = _book_records(lines, product_id)
    first = next(records, None)
    if first is None or first["type"] != "snapshot":
        raise ValueError(f"Expected an opening snapshot for {product_id}.")

    snapshot = BookSnapshot(
        timestamp=datetime.fromisoformat(first["time"]),
        bids=tuple((float(price), float(size)) for price, size in first["bids"]),
        asks=tuple((float(price), float(size)) for price, size in first["asks"]),
    )
    # TODO: Verify a real recording and handle reconnect snapshots separately.
    yield from replay_top_of_book(snapshot, _updates(records))


def _book_records(lines: Iterable[str], product_id: str) -> Iterator[dict]:
    for line in lines:
        if not line.strip():
            continue
        record = json.loads(line)
        if (
            record.get("type") in ("snapshot", "l2update")
            and record.get("product_id") == product_id
        ):
            if not record.get("time"):
                raise ValueError("Book record is missing its timestamp.")
            yield record


def _updates(records: Iterable[dict]) -> Iterator[BookUpdate]:
    for record in records:
        if record["type"] != "l2update":
            raise ValueError("Unexpected second snapshot in this recording.")
        bids: list[Level] = []
        asks: list[Level] = []
        for side, price, size in record["changes"]:
            level = (float(price), float(size))
            if side == "buy":
                bids.append(level)
            elif side == "sell":
                asks.append(level)
            else:
                raise ValueError(f"Unknown book side: {side}")
        yield BookUpdate(
            datetime.fromisoformat(record["time"]), tuple(bids), tuple(asks)
        )