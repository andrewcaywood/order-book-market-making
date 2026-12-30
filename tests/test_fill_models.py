from datetime import datetime, timedelta, timezone
from unittest import TestCase

from market_making.simulator import MarketEvent, Simulator, SimulatorConfig


START = datetime(2025, 1, 1, tzinfo=timezone.utc)
NEXT = START + timedelta(seconds=1)


class FillModelTests(TestCase):
    def test_trade_at_quote_only_fills_under_touch(self) -> None:
        for side, aggressor, price in (("buy", "sell", 99), ("sell", "buy", 101)):
            for model, expected in (
                ("volume_limited_trade_through", 0),
                ("optimistic_touch", 0.25),
            ):
                with self.subTest(side=side, model=model):
                    sim = Simulator(SimulatorConfig(fill_assumption=model))
                    sim.on_event(MarketEvent(START, 99, 101))
                    order = sim.submit_order(side, price)
                    sim.on_event(MarketEvent(NEXT, 99, 101))
                    self.assertEqual(sim.fills, [])

                    sim.on_event(MarketEvent(NEXT, 99, 101, price, 0.25, aggressor))
                    self.assertEqual(order.filled_quantity, expected)
                    self.assertEqual(order.remaining_quantity, 1 - expected)

    def test_touch_shares_volume_in_price_time_order(self) -> None:
        sim = Simulator(SimulatorConfig(fill_assumption="optimistic_touch"))
        sim.on_event(MarketEvent(START, 99, 101))
        first = sim.submit_order("buy", 99)
        second = sim.submit_order("buy", 99)
        better = sim.submit_order("buy", 100)
        sim.on_event(MarketEvent(NEXT, 99, 101, 99, 1.5, "sell"))

        self.assertEqual(better.filled_quantity, 1)
        self.assertEqual(first.filled_quantity, 0.5)
        self.assertEqual(second.filled_quantity, 0)
        self.assertEqual(sim.position.inventory, 1.5)

    def test_unknown_model_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            SimulatorConfig(fill_assumption="unknown")