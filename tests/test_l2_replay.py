from datetime import datetime, timedelta, timezone
from unittest import TestCase

from market_making.l2_replay import BookSnapshot, BookUpdate, replay_top_of_book


START = datetime(2026, 1, 1, tzinfo=timezone.utc)
NEXT = START + timedelta(seconds=1)
SNAPSHOT = BookSnapshot(
    START, bids=((98, 3), (99, 2)), asks=((102, 4), (101, 2))
)


class L2ReplayTests(TestCase):
    def test_reads_best_prices_from_snapshot(self) -> None:
        event, = replay_top_of_book(SNAPSHOT)

        self.assertEqual(event.timestamp, START)
        self.assertEqual((event.best_bid, event.best_ask), (99, 101))

    def test_reconstructs_top_after_inserts_and_deletes(self) -> None:
        later = NEXT + timedelta(seconds=1)
        updates = [
            BookUpdate(NEXT, bids=((100, 1),)),
            BookUpdate(NEXT, asks=((101, 0),)),
            BookUpdate(later, bids=((100, 0),), asks=((101.5, 2),)),
        ]
        events = list(replay_top_of_book(SNAPSHOT, updates))

        self.assertEqual(
            [(event.best_bid, event.best_ask) for event in events],
            [(99, 101), (100, 101), (100, 102), (99, 101.5)],
        )
        self.assertEqual(
            [event.timestamp for event in events],
            [START, NEXT, NEXT, later],
        )

    def test_resumes_after_one_side_is_restored(self) -> None:
        updates = [
            BookUpdate(NEXT, asks=((101, 0), (102, 0))),
            BookUpdate(NEXT + timedelta(seconds=1), asks=((103, 1),)),
        ]
        events = list(replay_top_of_book(SNAPSHOT, updates))

        self.assertEqual(
            [(event.best_bid, event.best_ask) for event in events],
            [(99, 101), (99, 103)],
        )

    def test_rejects_out_of_order_updates(self) -> None:
        updates = [BookUpdate(NEXT), BookUpdate(START)]

        with self.assertRaisesRegex(ValueError, "chronological"):
            list(replay_top_of_book(SNAPSHOT, updates))