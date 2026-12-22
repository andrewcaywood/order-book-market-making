from datetime import datetime, timedelta, timezone
from unittest import TestCase

from market_making.simulator import MarketEvent, Simulator, SimulatorConfig


START = datetime(2026, 1, 1, tzinfo=timezone.utc)
DELAY = timedelta(milliseconds=10)
TICK = timedelta(microseconds=1)


def sell_trade(timestamp: datetime) -> MarketEvent:
    return MarketEvent(
        timestamp=timestamp,
        best_bid=98,
        best_ask=101,
        trade_price=98,
        trade_quantity=1,
        aggressor_side="sell",
    )


class OrderTimingTests(TestCase):
    def test_order_can_fill_at_activation_timestamp(self) -> None:
        simulator = Simulator(SimulatorConfig(activation_delay=DELAY))
        simulator.on_event(MarketEvent(START, 99, 101))
        order = simulator.submit_order("buy", 99, 1)
        due = START + DELAY

        simulator.on_event(sell_trade(due - TICK))
        self.assertEqual(order.status, "pending")
        self.assertEqual(simulator.fills, [])

        simulator.on_event(sell_trade(due))
        self.assertEqual(order.status, "filled")
        self.assertEqual(len(simulator.fills), 1)
        self.assertEqual(simulator.fills[0].order_id, order.order_id)
        self.assertEqual(simulator.fills[0].timestamp, due)

    def test_order_cannot_fill_at_cancellation_timestamp(self) -> None:
        simulator = Simulator(SimulatorConfig(cancellation_delay=DELAY))
        simulator.on_event(MarketEvent(START, 99, 101))
        order = simulator.submit_order("buy", 99, 1)

        requested_at = START + TICK
        simulator.on_event(MarketEvent(requested_at, 99, 101))
        simulator.cancel_order(order.order_id)
        due = requested_at + DELAY

        simulator.on_event(MarketEvent(due - TICK, 99, 101))
        self.assertEqual(order.status, "active")

        simulator.on_event(sell_trade(due))
        self.assertEqual(order.status, "cancelled")
        self.assertEqual(simulator.fills, [])