from datetime import timedelta
from pathlib import Path

from market_making.coinbase_replay import replay_coinbase
from market_making.simulator import Simulator, SimulatorConfig
from market_making.strategies import InventoryAwareStrategy, SymmetricStrategy


CAPTURE = Path("data/coinbase_btc_usd_book_trades.jsonl")


def run_policy(events, strategy, config, wait_for_cancel):
    sim = Simulator(config)
    quotes = ()
    for event in events:
        sim.on_event(event)
        for order in quotes:
            sim.cancel_order(order.order_id)

        if wait_for_cancel and any(
            order.status in ("pending", "active") for order in quotes
        ):
            continue
        quotes = strategy.post(sim)
    return sim


def main():
    with (
        CAPTURE.open(encoding="utf-8") as books,
        CAPTURE.open(encoding="utf-8") as trades,
    ):
        events = tuple(replay_coinbase(books, trades))

    strategies = (
        SymmetricStrategy(0.005, tick_size=0.01),
        InventoryAwareStrategy(0.005, 1.0, tick_size=0.01),
    )
    for model in ("volume_limited_trade_through", "optimistic_touch"):
        config = SimulatorConfig(
            activation_delay=timedelta(milliseconds=10),
            cancellation_delay=timedelta(milliseconds=20),
            order_size=0.001,
            max_inventory=0.01,
            fee_rate=0.0001,
            fill_assumption=model,
        )
        for strategy in strategies:
            for wait in (False, True):
                sim = run_policy(events, strategy, config, wait)
                peak = max(abs(row.inventory) for row in sim.history)
                label = "wait" if wait else "immediate"
                print(
                    f"{model} {type(strategy).__name__} {label}: "
                    f"fills={len(sim.fills)}, peak={peak:.8f} BTC, "
                    f"fees={sim.position.fees_paid:.6f} USD, "
                    f"net MTM={sim.position.mtm_value:.6f} USD"
                )


if __name__ == "__main__":
    main()