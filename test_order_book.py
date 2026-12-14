import unittest

from order_book import Order, OrderBook, Trade


class OrderBookTests(unittest.TestCase):
    def setUp(self):
        self.book = OrderBook()

    def submit(self, order_id, side, price, quantity):
        return self.book.submit(Order(order_id, side, price, quantity))

    def test_empty_book(self):
        self.assertIsNone(self.book.best_bid)
        self.assertIsNone(self.book.best_ask)
        self.assertEqual(self.book.depth("buy"), [])

    def test_non_crossing_orders_rest(self):
        self.submit("B", "buy", 99, 2)
        self.submit("S", "sell", 101, 3)
        self.assertEqual(self.book.best_bid, 99)
        self.assertEqual(self.book.best_ask, 101)

    def test_full_fill_at_maker_price(self):
        self.submit("S", "sell", 100, 5)
        trades = self.submit("B", "buy", 105, 5)
        self.assertEqual(trades, [Trade("B", "S", 100, 5)])
        self.assertIsNone(self.book.best_ask)
        self.assertIsNone(self.book.best_bid)

    def test_sell_crosses_highest_bid(self):
        self.submit("B1", "buy", 99, 3)
        self.submit("B2", "buy", 101, 3)
        self.assertEqual(self.submit("S", "sell", 98, 2),
                         [Trade("B2", "S", 101, 2)])
        self.assertEqual(self.book.depth("buy"), [(101, 1), (99, 3)])

    def test_price_priority(self):
        self.submit("S1", "sell", 103, 2)
        self.submit("S2", "sell", 101, 2)
        self.assertEqual(self.submit("B", "buy", 103, 3),
                         [Trade("B", "S2", 101, 2), Trade("B", "S1", 103, 1)])

    def test_fifo_after_partial_fill(self):
        self.submit("S1", "sell", 100, 5)
        self.submit("S2", "sell", 100, 5)
        self.submit("B1", "buy", 100, 2)
        self.assertEqual(self.submit("B2", "buy", 100, 4),
                         [Trade("B2", "S1", 100, 3), Trade("B2", "S2", 100, 1)])
        self.assertEqual(self.book.depth("sell"), [(100, 4)])

    def test_unfilled_remainder_rests_at_limit(self):
        self.submit("S", "sell", 100, 2)
        self.submit("B", "buy", 101, 6)
        self.assertEqual(self.book.depth("buy"), [(101, 4)])
        self.assertIsNone(self.book.best_ask)

    def test_does_not_cross_limit(self):
        self.submit("S1", "sell", 100, 2)
        self.submit("S2", "sell", 102, 2)
        self.assertEqual(self.submit("B", "buy", 101, 5),
                         [Trade("B", "S1", 100, 2)])
        self.assertEqual(self.book.depth("sell"), [(102, 2)])
        self.assertEqual(self.book.depth("buy"), [(101, 3)])

    def test_cancel_and_remove_empty_level(self):
        self.submit("B1", "buy", 100, 2)
        self.submit("B2", "buy", 99, 1)
        self.assertTrue(self.book.cancel("B1"))
        self.assertFalse(self.book.cancel("B1"))
        self.assertEqual(self.book.best_bid, 99)

    def test_cancel_middle_order_keeps_fifo(self):
        for i in range(3):
            self.submit(f"B{i}", "buy", 100, 1)
        self.assertTrue(self.book.cancel("B1"))
        self.assertEqual(self.submit("S", "sell", 100, 2),
                         [Trade("B0", "S", 100, 1), Trade("B2", "S", 100, 1)])

    def test_price_level_can_be_recreated(self):
        self.submit("S1", "sell", 100, 1)
        self.book.cancel("S1")
        self.submit("S2", "sell", 100, 2)
        self.assertEqual(self.book.depth("sell"), [(100, 2)])

    def test_duplicate_id_rejected_even_after_fill(self):
        self.submit("S", "sell", 100, 1)
        self.submit("B", "buy", 100, 1)
        with self.assertRaises(ValueError):
            self.submit("S", "sell", 101, 1)

    def test_invalid_input_leaves_id_reusable(self):
        for bad in [Order("A", "buy", 0, 1), Order("A", "buy", 100, -1),
                    Order("A", "buy", 100.5, 1), Order("A", "wrong", 100, 1),
                    Order("", "buy", 100, 1), Order("A", "buy", True, 1)]:
            with self.subTest(order=bad):
                with self.assertRaises(ValueError):
                    self.book.submit(bad)
        self.submit("A", "buy", 100, 1)
        self.assertEqual(self.book.best_bid, 100)

    def test_depth_aggregates_and_sorts(self):
        self.submit("B1", "buy", 99, 2)
        self.submit("B2", "buy", 100, 1)
        self.submit("B3", "buy", 100, 4)
        self.assertEqual(self.book.depth("buy"), [(100, 5), (99, 2)])


if __name__ == "__main__":
    unittest.main()
