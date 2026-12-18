"""A book offered for sale by Antiquus Bookstore."""

# Every book marked as on sale gets the same discount. A single fixed
# rate keeps the price list and the code simple.
SALE_DISCOUNT = 0.20
SALE_TEXT = f"SALE -{int(SALE_DISCOUNT * 100)}%"


class StoreItem:
    """One cover type of a book in the bookstore, with its stock.

    Paperback and hardcover are separate items with their own stock.
    The bookstore has its own stock, so selling a book never changes
    the library copies.
    """

    def __init__(self, book, cover_type, price, stock, on_sale):
        self.book = book
        self.cover_type = cover_type
        self.price = price
        self.stock = stock
        self.on_sale = on_sale

    def item_id(self):
        """Return the code of the item, e.g. "B001-P" or "B001-H"."""
        return f"{self.book.book_id}-{self.cover_type[0].upper()}"

    def label(self, max_length=None):
        """Return the title with the cover type, e.g. "Dune (hardcover)".

        With max_length only the title is shortened, so the cover type
        always stays readable.
        """
        title = self.book.title
        cover = f" ({self.cover_type})"
        if max_length is not None and len(title) + len(cover) > max_length:
            title = title[:max_length - len(cover) - 3] + "..."
        return title + cover

    def full_price(self):
        """Return the normal price of one copy."""
        return self.price

    def unit_price(self):
        """Return the price of one copy after the sale discount."""
        if self.on_sale:
            return round(self.full_price() * (1 - SALE_DISCOUNT), 2)
        return self.full_price()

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
                    f"({SALE_TEXT}, was €{self.full_price():.2f})")
        return f"€{self.full_price():.2f}"

    def to_row(self):
        """Return the item as a dictionary for the CSV file."""
        return {
            "book_id": self.book.book_id,
            "cover_type": self.cover_type,
            "price": f"{self.price:.2f}",
            "stock": self.stock,
            "on_sale": "yes" if self.on_sale else "no",
        }

    def __str__(self):
        return f"{self.label()} - {self.price_text()}"
