from collections.abc import Iterable, Iterator
from dataclasses import replace
from heapq import merge
from operator import attrgetter

from .coinbase_l2 import replay_coinbase_l2
from .coinbase_trades import replay_matches
from .simulator import MarketEvent


def replay_coinbase(
    book_lines: Iterable[str],
    trade_lines: Iterable[str],
    product_id: str = "BTC-USD",
) -> Iterator[MarketEvent]:
    books = replay_coinbase_l2(book_lines, product_id)
    book = next(books, None)
    if book is None:
        raise ValueError("Expected a two-sided opening book.")

    yield book
    trades = replay_matches(trade_lines, book, product_id)
    # At a tie, use the quote from before the batch.
    for event in merge(trades, books, key=attrgetter("timestamp")):
        if event.trade_price is None:
            book = event
            yield book
        else:
            yield replace(event, best_bid=book.best_bid, best_ask=book.best_ask)