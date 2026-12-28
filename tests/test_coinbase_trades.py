from datetime import datetime, timezone
from unittest import TestCase

from market_making.coinbase_trades import replay_matches
from market_making.simulator import MarketEvent, Simulator


START = datetime(2025, 1, 1, tzinfo=timezone.utc)
BOOK = MarketEvent(START, 99, 101)


class CoinbaseTradeTests(TestCase):
    def test_maker_sides_and_trade_volume(self) -> None:
        lines = [
            '{"type":"last_match","product_id":"BTC-USD"}',
            '{"type":"match","product_id":"ETH-USD"}',
            '{"type":"match","product_id":"BTC-USD","side":"buy",'
            '"price":"98","size":"0.25","time":"2025-01-01T00:00:01Z"}',
            '{"type":"match","product_id":"BTC-USD","side":"sell",'
            '"price":"102","size":"0.5","time":"2025-01-01T00:00:02Z"}',
        ]
        events = list(replay_matches(lines, BOOK))
        self.assertEqual([e.aggressor_side for e in events], ["sell", "buy"])
        self.assertEqual([e.timestamp.second for e in events], [1, 2])

        sim = Simulator()
        sim.on_event(BOOK)
        sim.submit_order("buy", 99)
        sim.submit_order("sell", 101)
        sim.run(events)

        self.assertEqual(
            [(fill.side, fill.quantity) for fill in sim.fills],
            [("buy", 0.25), ("sell", 0.5)],
        )
        self.assertEqual(sim.position.inventory, -0.25)

    def test_rejects_trade_before_book(self) -> None:
        lines = [
            '{"type":"match","product_id":"BTC-USD","side":"buy",'
            '"price":"98","size":"1","time":"2024-12-31T23:59:59Z"}',
        ]
        with self.assertRaisesRegex(ValueError, "chronological"):
            list(replay_matches(lines, BOOK))