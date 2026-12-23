from unittest import TestCase

from market_making.scenarios import (
    adverse_selection,
    replay,
    stable_market,
    upward_drift,
)
from market_making.simulator import SimulatorConfig
from market_making.strategies import InventoryAwareStrategy, SymmetricStrategy


SYMMETRIC = SymmetricStrategy(half_spread=1)
INVENTORY_AWARE = InventoryAwareStrategy(half_spread=1, sensitivity=1)
CONFIG = SimulatorConfig(order_size=1, max_inventory=2, fee_rate=0.01)
INITIAL_CASH = 1000


class ScenarioTests(TestCase):
    def test_stable_market_partial_fills_and_round_trip(self) -> None:
        events = stable_market()
        cases = (
            (SYMMETRIC, 101, 1.0, 1000.0),
            (INVENTORY_AWARE, 100.5, 0.9975, 999.7525),
        )
        for strategy, ask, fees, ending_cash in cases:
            with self.subTest(strategy=strategy):
                sim = replay(events, strategy, CONFIG, INITIAL_CASH)
                buy, sell = sim.fills
                self.assertEqual((buy.side, sell.side), ("buy", "sell"))
                self.assertEqual((buy.price, sell.price), (99, ask))
                self.assertEqual((buy.quantity, sell.quantity), (0.5, 0.5))
                self.assertAlmostEqual(buy.fee, 0.495)
                for fill in (buy, sell):
                    order = sim.orders[fill.order_id]
                    self.assertEqual(order.quantity, 1)
                    self.assertEqual(order.remaining_quantity, 0.5)
                self.assertEqual(sim.orders[buy.order_id].status, "cancelled")
                self.assertEqual(sim.history[0].inventory, 0)
                self.assertEqual(sim.history[1].inventory, 0.5)
                self.assertAlmostEqual(sim.history[1].cash, 950.005)
                self.assertAlmostEqual(sim.history[1].mtm_value, 1000.005)
                self.assertEqual(sim.position.inventory, 0)
                self.assertAlmostEqual(sim.position.fees_paid, fees)
                self.assertAlmostEqual(sim.position.cash, ending_cash)
                self.assertAlmostEqual(sim.position.mtm_value, ending_cash)

    def test_upward_drift_respects_short_limit(self) -> None:
        events = upward_drift()
        cases = (
            (SYMMETRIC, 102, 994.97),
            (INVENTORY_AWARE, 103, 995.96),
        )
        for strategy, second_ask, ending_mtm in cases:
            with self.subTest(strategy=strategy):
                sim = replay(events, strategy, CONFIG, INITIAL_CASH)
                self.assertEqual(
                    [row.inventory for row in sim.history], [0, -1, -2, -2]
                )
                self.assertEqual(
                    [(fill.side, fill.price) for fill in sim.fills],
                    [("sell", 101), ("sell", second_ask)],
                )
                self.assertEqual(sim.position.midpoint, 103)
                self.assertAlmostEqual(sim.position.mtm_value, ending_mtm)

    def test_adverse_mark_after_buy_without_another_fill(self) -> None:
        events = adverse_selection()
        for strategy in (SYMMETRIC, INVENTORY_AWARE):
            with self.subTest(strategy=strategy):
                sim = replay(events, strategy, CONFIG, INITIAL_CASH)
                self.assertEqual(len(sim.fills), 1)
                self.assertEqual(sim.fills[0].timestamp, events[1].timestamp)
                after_fill, after_drop = sim.history[1:]
                self.assertEqual(after_fill.inventory, 0.5)
                self.assertEqual(after_drop.inventory, after_fill.inventory)
                self.assertEqual(after_drop.cash, after_fill.cash)
                self.assertEqual(after_drop.fees_paid, after_fill.fees_paid)
                self.assertEqual(sim.position.midpoint, 97)
                self.assertAlmostEqual(after_drop.mtm_value, 998.505)
                self.assertAlmostEqual(
                    after_drop.mtm_value - after_fill.mtm_value, -1.5
                )