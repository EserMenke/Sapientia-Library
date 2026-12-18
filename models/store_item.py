"""A book offered for sale by Antiquus Bookstore."""

# Every book marked as on sale gets the same discount. A single fixed
# rate keeps the price list and the code simple.
SALE_DISCOUNT = 0.20


class StoreItem:
    """Price, stock and sale status of one book in the bookstore.

    The bookstore has its own stock, so selling a book never changes
    the library copies.
    """

    def __init__(self, book, price, stock, on_sale):
        self.book = book
        self.price = price
        self.stock = stock
        self.on_sale = on_sale

    def unit_price(self):
        """Return the price of one copy after the sale discount."""
        if self.on_sale:
            return round(self.price * (1 - SALE_DISCOUNT), 2)
        return self.price

    def is_in_stock(self):
        """Return True if at least one copy can be sold."""
        return self.stock > 0

    def has_enough(self, quantity):
        """Return True if the requested quantity can be supplied."""
        return quantity <= self.stock

    def reduce_stock(self, quantity):
        """Remove sold copies from the stock."""
        self.stock -= quantity

    def price_text(self):
        """Return the price as shown to customers."""
        if self.on_sale:
            return (f"€{self.unit_price():.2f} "
                    f"(SALE -20%, was €{self.price:.2f})")
        return f"€{self.price:.2f}"

    def to_row(self):
        """Return the item as a dictionary for the CSV file."""
        return {
            "book_id": self.book.book_id,
            "price": f"{self.price:.2f}",
            "stock": self.stock,
            "on_sale": "yes" if self.on_sale else "no",
        }

    def __str__(self):
        return f"{self.book.title} - {self.price_text()}"
