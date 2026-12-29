from pathlib import Path
from unittest import TestCase

from market_making.coinbase_replay import replay_coinbase


SAMPLE = Path(__file__).with_name("fixtures") / "coinbase_btc_usd_l2.jsonl"


class CoinbaseReplayTests(TestCase):
    def test_trade_uses_latest_prior_quote(self) -> None:
        trades = [
            '{"type":"match","product_id":"BTC-USD","side":"buy",'
            '"price":"10000","size":"0.25","time":"2025-01-01T00:00:01Z"}',
            '{"type":"match","product_id":"BTC-USD","side":"sell",'
            '"price":"10000.50","size":"0.5","time":"2025-01-01T00:00:02Z"}',
        ]
        with SAMPLE.open(encoding="utf-8") as books:
            events = list(replay_coinbase(books, trades))

        self.assertEqual(
            [(e.best_bid, e.best_ask, e.trade_price) for e in events],
            [
                (10000, 10001, None),
                (10000, 10001, 10000),
                (9999, 10000.5, None),
                (10000, 10000.5, None),
                (10000, 10000.5, 10000.5),
            ],
        )
        self.assertEqual(events[1].timestamp, events[2].timestamp)
        self.assertEqual(events[1].aggressor_side, "sell")
        self.assertEqual(events[4].trade_quantity, 0.5)