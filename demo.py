"""Show price-time priority through a few limit orders."""

from order_book import Order, OrderBook


def main() -> None:
    book = OrderBook()
    for order in [
        Order("S1", "sell", 101, 5),
        Order("S2", "sell", 101, 4),
        Order("S3", "sell", 102, 8),
        Order("B1", "buy", 100, 3),
        Order("B2", "buy", 102, 12),
    ]:
        print(f"Submit: {order}")
        for trade in book.submit(order):
            print(f"  Trade: {trade.quantity} @ {trade.price} "
                  f"({trade.buy_id} / {trade.sell_id})")
    print("Bids:", book.depth("buy"))
    print("Asks:", book.depth("sell"))
    print("Best bid / ask:", book.best_bid, "/", book.best_ask)


if __name__ == "__main__":
    main()
