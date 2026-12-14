"""A small, single-threaded limit order book with price-time priority."""

from bisect import insort
from collections import OrderedDict
from dataclasses import dataclass
from typing import Literal

Side = Literal["buy", "sell"]


@dataclass(frozen=True)
class Order:
    order_id: str
    side: Side
    price: int       # integer price ticks, not floats
    quantity: int


@dataclass(frozen=True)
class Trade:
    buy_id: str
    sell_id: str
    price: int
    quantity: int


class OrderBook:
    def __init__(self) -> None:
        # Prices are sorted ascending; highest bid and lowest ask win.
        self._prices = {"buy": [], "sell": []}
        self._levels: dict[Side, dict[int, OrderedDict[str, Order]]] = {
            "buy": {}, "sell": {}
        }
        self._active: dict[str, Order] = {}
        self._seen: set[str] = set()

    @property
    def best_bid(self) -> int | None:
        prices = self._prices["buy"]
        return prices[-1] if prices else None

    @property
    def best_ask(self) -> int | None:
        prices = self._prices["sell"]
        return prices[0] if prices else None

    def submit(self, order: Order) -> list[Trade]:
        """Match against resting orders, then queue any unfilled quantity."""
        if not isinstance(order.order_id, str) or not order.order_id:
            raise ValueError("Order ID must be a non-empty string")
        if order.order_id in self._seen:
            raise ValueError("Duplicate order ID")
        if order.side not in ("buy", "sell"):
            raise ValueError("Invalid side")
        if type(order.price) is not int or order.price <= 0:
            raise ValueError("Price must be a positive integer")
        if type(order.quantity) is not int or order.quantity <= 0:
            raise ValueError("Quantity must be a positive integer")

        self._seen.add(order.order_id)
        opposite: Side = "sell" if order.side == "buy" else "buy"
        remaining = order.quantity
        trades: list[Trade] = []

        while remaining:
            best = self.best_ask if order.side == "buy" else self.best_bid
            if best is None:
                break
            if order.side == "buy" and order.price < best:
                break
            if order.side == "sell" and order.price > best:
                break

            queue = self._levels[opposite][best]
            resting = next(iter(queue.values()))
            quantity = min(remaining, resting.quantity)
            buy_id, sell_id = (
                (order.order_id, resting.order_id)
                if order.side == "buy" else (resting.order_id, order.order_id)
            )
            # A trade executes at the resting (maker) order's price.
            trades.append(Trade(buy_id, sell_id, resting.price, quantity))
            remaining -= quantity

            if quantity == resting.quantity:
                self.cancel(resting.order_id)
            else:
                updated = Order(resting.order_id, opposite, best,
                                resting.quantity - quantity)
                queue[resting.order_id] = updated  # preserves FIFO position
                self._active[resting.order_id] = updated

        if remaining:
            self._rest(Order(order.order_id, order.side, order.price, remaining))
        return trades

    def _rest(self, order: Order) -> None:
        levels = self._levels[order.side]
        if order.price not in levels:
            levels[order.price] = OrderedDict()
            insort(self._prices[order.side], order.price)
        levels[order.price][order.order_id] = order
        self._active[order.order_id] = order

    def cancel(self, order_id: str) -> bool:
        """Remove a resting order; return False if it is not active."""
        order = self._active.pop(order_id, None)
        if order is None:
            return False
        levels = self._levels[order.side]
        queue = levels[order.price]
        del queue[order_id]
        if not queue:
            del levels[order.price]
            self._prices[order.side].remove(order.price)
        return True

    def depth(self, side: Side) -> list[tuple[int, int]]:
        """Return (price, total quantity) pairs, best price first."""
        if side not in ("buy", "sell"):
            raise ValueError("Invalid side")
        prices = self._prices[side]
        ordered = reversed(prices) if side == "buy" else iter(prices)
        return [
            (price, sum(order.quantity for order in self._levels[side][price].values()))
            for price in ordered
        ]
