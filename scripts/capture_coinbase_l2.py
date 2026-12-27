import asyncio
import json
from pathlib import Path

from websockets.asyncio.client import connect

from market_making.coinbase_l2 import replay_coinbase_l2


URL = "wss://ws-feed.exchange.coinbase.com"
PRODUCT = "BTC-USD"
OUTPUT = Path("data/coinbase_btc_usd_sample.jsonl")


async def capture() -> None:
    subscription = {
        "type": "subscribe",
        "product_ids": [PRODUCT],
        "channels": ["level2_batch"],
    }
    records = []
    async with connect(URL, max_size=32 * 1024 * 1024) as socket:
        await socket.send(json.dumps(subscription))
        async with asyncio.timeout(30):
            while len(records) < 11:
                raw = await socket.recv()
                message = json.loads(raw)
                kind = message["type"]
                if kind == "error":
                    raise RuntimeError(message["message"])
                if kind in ("snapshot", "l2update"):
                    records.append(raw)

    events = list(replay_coinbase_l2(records, PRODUCT))
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("x", encoding="utf-8") as file:
        for record in records:
            file.write(record + "\n")

    for event in events:
        print(event.timestamp, event.best_bid, event.best_ask)


# TODO: Compare the first update against the raw snapshot by hand.
if __name__ == "__main__":
    asyncio.run(capture())