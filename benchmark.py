"""Measure local matching latency with paired synthetic orders."""

import argparse
import platform
from statistics import median
from time import perf_counter_ns

from order_book import Order, OrderBook


def main(pairs: int) -> None:
    book = OrderBook()
    # Construct the inputs outside timed sections to measure submit itself.
    orders = [
        (Order(f"S{i}", "sell", 101, 10), Order(f"B{i}", "buy", 101, 10))
        for i in range(pairs + 1_000)
    ]
    for sell, buy in orders[:1000]:
        book.submit(sell)
        book.submit(buy)

    latencies = []
    trades = 0
    start = perf_counter_ns()
    for sell, buy in orders[1000:]:
        before = perf_counter_ns()
        book.submit(sell)
        latencies.append(perf_counter_ns() - before)

        before = perf_counter_ns()
        result = book.submit(buy)
        latencies.append(perf_counter_ns() - before)
        trades += len(result)
    elapsed = (perf_counter_ns() - start) / 1e9

    latencies.sort()
    p99 = latencies[(99 * len(latencies) + 99) // 100 - 1]
    assert trades == pairs and book.best_bid is None and book.best_ask is None
    print(f"Python {platform.python_version()} | {platform.machine()}")
    print(f"Orders: {len(latencies):,}; trades: {trades:,}")
    print(f"Throughput: {len(latencies) / elapsed:,.0f} orders/s")
    print(f"Median submit latency: {median(latencies) / 1000:.2f} us")
    print(f"P99 submit latency: {p99 / 1000:.2f} us")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=int, default=25_000)
    args = parser.parse_args()
    if args.pairs <= 0:
        parser.error("--pairs must be positive")
    main(args.pairs)
