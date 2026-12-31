from datetime import timedelta
from pathlib import Path

from market_making.coinbase_replay import replay_coinbase
from market_making.simulator import Simulator, SimulatorConfig
from market_making.strategies import InventoryAwareStrategy, SymmetricStrategy


CAPTURE = Path("data/coinbase_btc_usd_book_trades.jsonl")


def check_overlap(events, strategy, config):
    sim = Simulator(config)
    quotes = ()
    overlaps = older_fills = 0
    for event in events:
        first_fill = len(sim.fills)
        sim.on_event(event)
        if event.trade_price is not None:
            side = "buy" if event.aggressor_side == "sell" else "sell"
            filled = {fill.order_id for fill in sim.fills[first_fill:]}
            live = [
                order for order in sim.orders.values()
                if order.side == side
                and (order.status == "active" or order.order_id in filled)
            ]
            if len(live) > 1:
                overlaps += 1
                older_fills += sum(order.order_id in filled for order in live[:-1])

        for order in quotes:
            sim.cancel_order(order.order_id)
        quotes = strategy.post(sim)
    return overlaps, older_fills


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
    print(f"Trades: {sum(event.trade_price is not None for event in events)}")
    for delay in (0, 10, 20):
        for model in ("volume_limited_trade_through", "optimistic_touch"):
            config = SimulatorConfig(
                activation_delay=timedelta(milliseconds=10),
                cancellation_delay=timedelta(milliseconds=delay),
                order_size=0.001,
                max_inventory=0.01,
                fee_rate=0.0001,
                fill_assumption=model,
            )
            for strategy in strategies:
                overlaps, fills = check_overlap(events, strategy, config)
                print(
                    f"cancel={delay}ms {model} {type(strategy).__name__}: "
                    f"overlapping trades={overlaps}, older fills={fills}"
                )


if __name__ == "__main__":
    main()