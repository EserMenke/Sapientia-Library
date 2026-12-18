"""Antiquus Bookstore, the library's partner: stock, prices and orders.

Home delivery and card payment are shown as "work in progress". For now
an order can only be picked up at the library and paid on delivery.
"""

import dates
import file_manager
from exceptions import EmptyCartError, NotFoundError, OutOfStockError
from models.order import Order
from models.store_item import StoreItem

STOCK_FILE = "store_stock.csv"
ORDERS_FILE = "orders.csv"

STOCK_FIELDS = ["book_id", "cover_type", "price", "stock", "on_sale"]
ORDER_FIELDS = ["order_id", "username", "order_date", "delivery",
                "payment", "items", "total"]

# Volume discount on the whole order: (minimum number of books, rate).
# Checked from the largest tier down, so 10 books get 20%, not 10%.
TIER_DISCOUNTS = [(10, 0.20), (5, 0.15), (3, 0.10)]


class Bookstore:
    """Sells books to library members."""

    def __init__(self, library, data_folder=file_manager.DATA_FOLDER):
        self.library = library
        self.data_folder = data_folder
        self.items = {}    # item id ("B001-P") -> StoreItem
        self.orders = []

    # Loading and saving

    def load(self):
        """Read the stock and order files."""
        for row in file_manager.read_rows(STOCK_FILE, self.data_folder):
            book = self.library.books.get(row["book_id"])
            if book is None:
                continue
            item = StoreItem(book, row["cover_type"], float(row["price"]),
                             int(row["stock"]), row["on_sale"] == "yes")
            self.items[item.item_id()] = item

        for row in file_manager.read_rows(ORDERS_FILE, self.data_folder):
            order = Order(
                row["username"],
                row["order_id"],
                dates.parse_date(row["order_date"]),
                row["delivery"],
                row["payment"],
                float(row["total"]),
            )
            order.load_items_from_text(row["items"])
            self.orders.append(order)

    def save_stock(self):
        """Write the current stock back to the stock file."""
        rows = []
        for item in self.items.values():
            rows.append(item.to_row())
        file_manager.write_rows(STOCK_FILE, STOCK_FIELDS, rows,
                                self.data_folder)

    # Shopping

    def get_item(self, item_id):
        """Return the StoreItem with this id, or raise NotFoundError."""
        item = self.items.get(item_id)
        if item is None:
            raise NotFoundError("Book in the bookstore", item_id)
        return item

    def items_for_book(self, book):
        """Return the items (paperback, hardcover) sold for a book."""
        result = []
        for item in self.items.values():
            if item.book is book:
                result.append(item)
        return result

    def add_to_cart(self, cart, item_id, quantity):
        """Add copies to the cart if there is enough stock.

        Raises ValueError for a quantity below 1 and OutOfStockError if the
        store does not have that many.
        """
        if quantity <= 0:
            raise ValueError("quantity must be at least 1")
        item = self.get_item(item_id)
        wanted = cart.quantity_of(item_id) + quantity
        if not item.has_enough(wanted):
            raise OutOfStockError(item.label(), wanted, item.stock)
        cart.add_item(item_id, quantity)

    def tier_rate(self, quantity):
        """Return the volume discount rate for a number of books."""
        for minimum, rate in TIER_DISCOUNTS:
            if quantity >= minimum:
                return rate
        return 0.0

    def calculate_totals(self, cart):
        """Work out the prices of a cart and return them in a dictionary.

        The sale price comes first, then the volume discount is taken off
        that. Keys: full_price, sale_savings, after_sale, tier_rate,
        tier_savings, total.
        """
        full_price = 0.0
        after_sale = 0.0
        for item_id, quantity in cart.items.items():
            item = self.get_item(item_id)
            full_price += item.full_price() * quantity
            after_sale += item.unit_price() * quantity
        full_price = round(full_price, 2)
        after_sale = round(after_sale, 2)
        rate = self.tier_rate(cart.total_quantity())
        # Every amount is rounded to cents before the next step uses it, so
        # the lines on the screen always add up to the total.
        tier_savings = round(after_sale * rate, 2)
        return {
            "full_price": full_price,
            "sale_savings": round(full_price - after_sale, 2),
            "after_sale": after_sale,
            "tier_rate": rate,
            "tier_savings": tier_savings,
            "total": round(after_sale - tier_savings, 2),
        }

    def tier_tip(self):
        """Return the volume discount tiers as one line of text."""
        parts = []
        for minimum, rate in reversed(TIER_DISCOUNTS):
            parts.append(f"{minimum}+ books {int(rate * 100)}% off")
        return ", ".join(parts) + "."

    def place_order(self, cart, delivery, payment, today=None):
        """Turn the cart into a saved order and reduce the stock.

        The stock of every book is checked before anything changes, so an
        order never goes through only halfway. Returns the order.
        """
        if cart.is_empty():
            raise EmptyCartError()
        for item_id, quantity in cart.items.items():
            item = self.get_item(item_id)
            if not item.has_enough(quantity):
                raise OutOfStockError(item.label(), quantity, item.stock)

        for item_id, quantity in cart.items.items():
            self.get_item(item_id).reduce_stock(quantity)

        # As in the library, the order date comes from current_date(), so
        # the ready date always follows the program's "today".
        if today is None:
            today = dates.current_date()
        cart.order_id = self._next_order_id()
        cart.order_date = today
        cart.delivery = delivery
        cart.payment = payment
        cart.total = self.calculate_totals(cart)["total"]

        self.orders.append(cart)
        self.save_stock()
        file_manager.append_row(ORDERS_FILE, ORDER_FIELDS, cart.to_row(),
                                self.data_folder)
        return cart

    def orders_for(self, username):
        """Return the orders of one member, newest first."""
        result = []
        for order in self.orders:
            if order.username.lower() == username.lower():
                result.append(order)
        result.reverse()
        return result

    def _next_order_id(self):
        """Return the next free order number, e.g. "#003"."""
        highest = 0
        for order in self.orders:
            number = int(order.order_id.lstrip("#"))
            if number > highest:
                highest = number
        # ":03d" means "at least three digits", so after #999 the number
        # simply grows to #1000 on its own.
        return f"#{highest + 1:03d}"
