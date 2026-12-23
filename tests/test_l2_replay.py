from datetime import datetime, timezone
from unittest import TestCase

from market_making.l2_replay import BookSnapshot, replay_top_of_book


START = datetime(2026, 1, 1, tzinfo=timezone.utc)
SNAPSHOT = BookSnapshot(
    START, bids=((98, 3), (99, 2)), asks=((102, 4), (101, 2))
)


class L2ReplayTests(TestCase):
    def test_reads_best_prices_from_snapshot(self) -> None:
        event, = replay_top_of_book(SNAPSHOT)

        self.assertEqual(event.timestamp, START)
        self.assertEqual((event.best_bid, event.best_ask), (99, 101))