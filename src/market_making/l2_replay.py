from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite

from .simulator import MarketEvent


Level = tuple[float, float]


@dataclass(frozen=True, slots=True)
class BookSnapshot:
    timestamp: datetime
    bids: tuple[Level, ...]
    asks: tuple[Level, ...]


def _apply_levels(book: dict[float, float], levels: tuple[Level, ...]) -> None:
    for price, size in levels:
        if not isfinite(price) or price <= 0:
            raise ValueError("Level price must be finite and positive.")
        if not isfinite(size) or size < 0:
            raise ValueError("Level size must be finite and nonnegative.")
        if size == 0:
            book.pop(price, None)
        else:
            book[price] = size


def replay_top_of_book(snapshot: BookSnapshot):
    bids: dict[float, float] = {}
    asks: dict[float, float] = {}
    if snapshot.timestamp.utcoffset() is None:
        raise ValueError("Book timestamps must be timezone-aware.")

    _apply_levels(bids, snapshot.bids)
    _apply_levels(asks, snapshot.asks)
    if bids and asks:
        timestamp = snapshot.timestamp.astimezone(timezone.utc)
        yield MarketEvent(timestamp, max(bids), min(asks))


# TODO: Carry these levels forward through the first batch of updates.