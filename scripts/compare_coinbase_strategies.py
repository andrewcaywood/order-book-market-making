from pathlib import Path

from market_making.coinbase_replay import replay_coinbase
from market_making.scenarios import replay
from market_making.simulator import SimulatorConfig
from market_making.strategies import InventoryAwareStrategy, SymmetricStrategy


CAPTURE = Path("data/coinbase_btc_usd_book_trades.jsonl")


def main() -> None:
    with (
        CAPTURE.open(encoding="utf-8") as books,
        CAPTURE.open(encoding="utf-8") as trades,
    ):
        events = tuple(replay_coinbase(books, trades))

    config = SimulatorConfig(order_size=0.001, max_inventory=0.01)
    strategies = (
        SymmetricStrategy(half_spread=0.005),
        InventoryAwareStrategy(half_spread=0.005, sensitivity=1.0),
    )

    print(f"{len(events)} events | {config}")
    for strategy in strategies:
        sim = replay(events, strategy, config)
        peak = max(abs(row.inventory) for row in sim.history)
        print(
            f"{strategy}: fills={len(sim.fills)}, "
            f"peak inventory={peak:.8f} BTC, "
            f"final inventory={sim.position.inventory:.8f} BTC, "
            f"MTM P&L={sim.position.mtm_value:.6f} USD"
        )


# TODO: Round quotes to the product's price increment and rerun this capture.
if __name__ == "__main__":
    main()