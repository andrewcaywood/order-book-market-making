from datetime import datetime, timedelta, timezone

from .models import Side
from .simulator import MarketEvent, Simulator, SimulatorConfig
from .strategies import SymmetricStrategy


START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _event(
    second: int,
    midpoint: float,
    aggressor: Side | None = None,
    quantity: float = 0.0,
) -> MarketEvent:
    bid, ask = midpoint - 2, midpoint + 2
    trade_price = None
    if aggressor == "sell":
        trade_price = bid
    elif aggressor == "buy":
        trade_price = ask
    return MarketEvent(
        timestamp=START + timedelta(seconds=second),
        best_bid=bid,
        best_ask=ask,
        trade_price=trade_price,
        trade_quantity=quantity,
        aggressor_side=aggressor,
    )


def stable_market() -> tuple[MarketEvent, ...]:
    return (
        _event(0, 100),
        _event(1, 100, "sell", 0.5),
        _event(2, 100, "buy", 0.5),
    )


def upward_drift() -> tuple[MarketEvent, ...]:
    return (
        _event(0, 100),
        _event(1, 101, "buy", 1),
        _event(2, 102, "buy", 1),
        _event(3, 103, "buy", 1),
    )


def downward_drift() -> tuple[MarketEvent, ...]:
    return (
        _event(0, 100),
        _event(1, 99, "sell", 1),
        _event(2, 98, "sell", 1),
        _event(3, 97, "sell", 1),
    )


def adverse_selection() -> tuple[MarketEvent, ...]:
    return (
        _event(0, 100),
        _event(1, 100, "sell", 0.5),
        _event(2, 97),
    )


def replay(
    events: tuple[MarketEvent, ...],
    strategy: SymmetricStrategy,
    config: SimulatorConfig,
    initial_cash: float = 0.0,
) -> Simulator:
    simulator = Simulator(config, initial_cash)
    quotes = ()
    for event in events:
        simulator.on_event(event)
        for order in quotes:
            simulator.cancel_order(order.order_id)
        quotes = strategy.post(simulator)
    return simulator