from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from market_making.coinbase_replay import replay_coinbase
from market_making.scenarios import replay
from market_making.simulator import SimulatorConfig
from market_making.strategies import InventoryAwareStrategy, SymmetricStrategy


TICK_SIZE = 0.01
CAPTURE = Path("data/coinbase_btc_usd_book_trades.jsonl")


def main() -> None:
    with (
        CAPTURE.open(encoding="utf-8") as books,
        CAPTURE.open(encoding="utf-8") as trades,
    ):
        events = tuple(replay_coinbase(books, trades))

    base = SimulatorConfig(order_size=0.001, max_inventory=0.01)
    delay = timedelta(milliseconds=10)
    delayed = replace(base, activation_delay=delay, cancellation_delay=delay)
    cases = (
        ("baseline", base),
        ("fees only", replace(base, fee_rate=0.0001)),
        ("delays only", delayed),
        ("fees and delays", replace(delayed, fee_rate=0.0001)),
    )
    strategies = (
        SymmetricStrategy(half_spread=0.005, tick_size=TICK_SIZE),
        InventoryAwareStrategy(
            half_spread=0.005, sensitivity=1.0, tick_size=TICK_SIZE
        ),
    )

    print(f"{len(events)} events")
    tick = Decimal(str(TICK_SIZE))
    for assumption in ("volume_limited_trade_through", "optimistic_touch"):
        for label, config in cases:
            settings = replace(config, fill_assumption=assumption)
            print(f"\n{label} | {settings}")
            for strategy in strategies:
                sim = replay(events, strategy, settings)
                for order in sim.orders.values():
                    if Decimal(str(order.price)) % tick:
                        raise ValueError(f"Off-tick order: {order.price}")
                peak = max(abs(row.inventory) for row in sim.history)
                position = sim.position
                print(
                    f"{strategy}: orders={len(sim.orders)}, fills={len(sim.fills)}, "
                    f"peak inventory={peak:.8f} BTC, "
                    f"final inventory={position.inventory:.8f} BTC, "
                    f"fees={position.fees_paid:.6f} USD, "
                    f"MTM P&L={position.mtm_value:.6f} USD"
                )


# TODO: Check how often delayed cancellations leave overlapping quotes.
if __name__ == "__main__":
    main()