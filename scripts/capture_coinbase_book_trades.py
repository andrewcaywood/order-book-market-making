import asyncio
import json
from datetime import datetime
from pathlib import Path

from websockets.asyncio.client import connect

from market_making.coinbase_replay import replay_coinbase


URL = "wss://ws-feed.exchange.coinbase.com"
PRODUCT = "BTC-USD"
OUTPUT = Path("data/coinbase_btc_usd_book_trades.jsonl")
SECONDS = 30


async def capture() -> None:
    subscription = {
        "type": "subscribe",
        "product_ids": [PRODUCT],
        "channels": ["level2_batch", "matches"],
    }
    OUTPUT.parent.mkdir(exist_ok=True)
    async with connect(URL, max_size=32 * 1024 * 1024) as socket:
        await socket.send(json.dumps(subscription))
        with OUTPUT.open("x", encoding="utf-8") as file:
            async with asyncio.timeout(10):
                while True:
                    raw = await socket.recv()
                    message = json.loads(raw)
                    if message["type"] == "error":
                        raise RuntimeError(message["message"])
                    if (
                        message["type"] == "snapshot"
                        and message["product_id"] == PRODUCT
                    ):
                        start = datetime.fromisoformat(message["time"])
                        file.write(raw + "\n")
                        break

            timer = asyncio.timeout(SECONDS)
            try:
                async with timer:
                    while True:
                        raw = await socket.recv()
                        message = json.loads(raw)
                        kind = message["type"]
                        if kind == "error":
                            raise RuntimeError(message["message"])
                        if message.get("product_id") != PRODUCT:
                            continue
                        if kind == "snapshot":
                            raise ValueError("Unexpected second snapshot.")
                        if kind not in ("l2update", "match"):
                            continue
                        if (
                            kind == "match"
                            and datetime.fromisoformat(message["time"]) < start
                        ):
                            continue
                        file.write(raw + "\n")
            except TimeoutError:
                if not timer.expired():
                    raise

    quotes = trades = 0
    with (
        OUTPUT.open(encoding="utf-8") as books,
        OUTPUT.open(encoding="utf-8") as matches,
    ):
        for event in replay_coinbase(books, matches, PRODUCT):
            if event.trade_price is None:
                quotes += 1
            else:
                trades += 1
    print(f"{OUTPUT}: {quotes} book events, {trades} trades")


# TODO: Check trade IDs for gaps and compare the first trade with its prior quote.
if __name__ == "__main__":
    asyncio.run(capture())