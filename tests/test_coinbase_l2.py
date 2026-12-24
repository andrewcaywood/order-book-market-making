from datetime import datetime, timezone
from pathlib import Path
from unittest import TestCase

from market_making.coinbase_l2 import replay_coinbase_l2


SAMPLE = Path(__file__).with_name("fixtures") / "coinbase_btc_usd_l2.jsonl"


class CoinbaseL2Tests(TestCase):
    def test_replays_snapshot_and_updates_in_recorded_order(self) -> None:
        with SAMPLE.open(encoding="utf-8") as lines:
            events = list(replay_coinbase_l2(lines))

        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        next_time = start.replace(second=1)
        self.assertEqual(
            [(event.timestamp, event.best_bid, event.best_ask) for event in events],
            [
                (start, 10000, 10001),
                (next_time, 9999, 10000.5),
                (next_time, 10000, 10000.5),
            ],
        )
        self.assertTrue(all(event.trade_price is None for event in events))

    def test_requires_snapshot_for_selected_product(self) -> None:
        with SAMPLE.open(encoding="utf-8") as lines:
            with self.assertRaisesRegex(ValueError, "opening snapshot"):
                list(replay_coinbase_l2(lines, product_id="ETH-USD"))