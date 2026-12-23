from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import chain
from math import isfinite

from .simulator import MarketEvent


Level = tuple[float, float]


@dataclass(frozen=True, slots=True)
class BookSnapshot:
    timestamp: datetime
    bids: tuple[Level, ...]
    asks: tuple[Level, ...]


@dataclass(frozen=True, slots=True)
class BookUpdate:
    timestamp: datetime
    bids: tuple[Level, ...] = ()
    asks: tuple[Level, ...] = ()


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


def replay_top_of_book(
    snapshot: BookSnapshot,
    updates: Iterable[BookUpdate] = (),
) -> Iterator[MarketEvent]:
    bids: dict[float, float] = {}
    asks: dict[float, float] = {}
    previous: datetime | None = None

    for message in chain((snapshot,), updates):
        if message.timestamp.utcoffset() is None:
            raise ValueError("Book timestamps must be timezone-aware.")
        timestamp = message.timestamp.astimezone(timezone.utc)
        if previous is not None and timestamp < previous:
            raise ValueError("Book updates must arrive in chronological order.")

        previous = timestamp
        _apply_levels(bids, message.bids)
        _apply_levels(asks, message.asks)
        if bids and asks:
            yield MarketEvent(timestamp, max(bids), min(asks))


# TODO: Map a sample from the historical feed into these book messages.