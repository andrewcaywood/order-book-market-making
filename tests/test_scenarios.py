from unittest import TestCase

from market_making.scenarios import replay, stable_market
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