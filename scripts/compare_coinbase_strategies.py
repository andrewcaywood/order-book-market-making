from dataclasses import replace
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

    config = SimulatorConfig(order_size=0.001, max_inventory=0.01)
    strategies = (
        SymmetricStrategy(half_spread=0.005, tick_size=TICK_SIZE),
        InventoryAwareStrategy(
            half_spread=0.005, sensitivity=1.0, tick_size=TICK_SIZE
        ),
    )

    print(f"{len(events)} events | {config}")
    for assumption in ("volume_limited_trade_through", "optimistic_touch"):
        print(f"\n{assumption}")
        settings = replace(config, fill_assumption=assumption)
        for strategy in strategies:
            sim = replay(events, strategy, settings)
            tick = Decimal(str(TICK_SIZE))
            for order in sim.orders.values():
                if Decimal(str(order.price)) % tick:
                    raise ValueError(f"Off-tick order: {order.price}")
            peak = max(abs(row.inventory) for row in sim.history)
            print(
                f"{strategy}: orders={len(sim.orders)}, fills={len(sim.fills)}, "
                f"peak inventory={peak:.8f} BTC, "
                f"final inventory={sim.position.inventory:.8f} BTC, "
                f"MTM P&L={sim.position.mtm_value:.6f} USD"
            )


# TODO: Repeat with fees and activation and cancellation delays.
if __name__ == "__main__":
    main()