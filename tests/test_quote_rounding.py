from datetime import datetime, timezone
from unittest import TestCase

from market_making.simulator import MarketEvent, Simulator
from market_making.strategies import InventoryAwareStrategy, Quotes, SymmetricStrategy


class QuoteRoundingTests(TestCase):
    def test_aligned_quotes_stay_on_the_same_ticks(self) -> None:
        strategy = SymmetricStrategy(0.005, tick_size=0.01)
        self.assertEqual(strategy.quotes(48005.935), Quotes(48005.93, 48005.94))

    def test_post_preserves_aligned_book_prices(self) -> None:
        sim = Simulator()
        now = datetime(2025, 1, 1, tzinfo=timezone.utc)
        sim.on_event(MarketEvent(now, 0.10, 0.20))
        strategy = SymmetricStrategy(0.05, tick_size=0.01)
        bid, ask = strategy.post(sim)
        self.assertEqual((bid.price, ask.price), (0.10, 0.20))

    def test_inventory_shift_rounds_outward(self) -> None:
        strategy = InventoryAwareStrategy(0.005, 1.0, tick_size=0.01)
        self.assertEqual(strategy.quotes(100.005, 0.001), Quotes(99.99, 100.01))
        self.assertEqual(strategy.quotes(100.005, -0.001), Quotes(100, 100.02))

    def test_nonpositive_tick_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            SymmetricStrategy(0.005, tick_size=0)