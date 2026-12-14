# Python Limit Order Book

A small, dependency-free matching engine for a single financial instrument. It demonstrates how a limit order book processes orders using **price-time priority**.

## Features

- Buy and sell limit orders with integer price ticks and quantities.
- Best bid and ask, FIFO within each price level, and aggregated market depth.
- Full and partial fills, execution at the resting order's price, and cancellation by ID.
- 14 unit tests and a local latency/throughput benchmark.

## Quick start

Requires Python 3.10+; no external packages.

```bash
python demo.py
python -m unittest -v
python benchmark.py --pairs 25000
```

### Example

A buy order for 12 units at a limit of 102 crosses the sell side:

| Resting sell order | Price | Quantity | Executed |
| --- | ---: | ---: | ---: |
| S1 (first) | 101 | 5 | 5 |
| S2 (second) | 101 | 4 | 4 |
| S3 | 102 | 8 | 3 |

All 12 units are filled. The remaining ask is 5 units at 102.

```python
from order_book import Order, OrderBook

book = OrderBook()
book.submit(Order("S1", "sell", 101, 5))
trades = book.submit(Order("B1", "buy", 102, 3))

print(trades)                 # Trade at 101 for 3 units
print(book.depth("sell"))    # [(101, 2)]
```

## Design

- `Order` and `Trade`: immutable dataclasses.
- `OrderBook`: holds two sorted lists of active prices (bids and asks), a dictionary of price levels, and an index of active orders by ID.
- Each price level is an `OrderedDict`, so orders at the same price match in insertion order, and an order can be cancelled directly by ID.
- When an incoming order crosses the opposite best price, the engine matches the oldest order at that price. Any remaining quantity rests at the incoming order's original limit price.

If **P** is the number of distinct price levels and **N** is the number of active orders:

| Operation | Time complexity |
| --- | --- |
| Best bid / ask | O(1) |
| Add to an existing price level | O(1) average |
| Insert / remove a price level | O(P) (list shifting / search) |
| Cancel without removing a level | O(1) average |
| Match | O(F + R × P) upper bound, for F fills and R removed price levels; excludes optionally inserting a new level |
| Full depth snapshot | O(N) |

Sorted lists make the implementation easy to understand; a balanced tree or indexed heap could improve price-level updates for large books. Integer prices avoid floating-point rounding errors.

## Benchmark

One local run (Python 3.12.16, x86-64, 50,000 synthetic order submissions and 25,000 trades, after warmup):

| Metric | Result |
| --- | ---: |
| Throughput | 490,509 orders/s |
| Median submit latency | 1.26 µs |
| P99 submit latency | 3.77 µs |

The benchmark alternates a resting sell and a matching buy at one price, constructs inputs before timing, and uses `perf_counter_ns`. It measures an in-process, single-level workload, not network or exchange latency. Results depend on hardware, workload, OS and Python version; rerun locally to compare.

## Files

- `order_book.py` — matching engine
- `demo.py` — small worked example
- `test_order_book.py` — unit tests
- `benchmark.py` — reproducible timing script

## Scope

Educational simulator, not production trading software. It has no exchange connectivity, live market data, trading strategy, persistence or concurrent order handling. Order IDs are retained in memory to reject reuse, so the ID history grows with the number of submissions.
