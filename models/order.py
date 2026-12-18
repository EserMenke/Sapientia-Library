"""Bookstore orders. An unsaved Order also serves as the shopping cart."""

from datetime import timedelta

from dates import date_to_text, format_date

HOME_DELIVERY = "home"
LIBRARY_PICKUP = "pickup"
CARD_PAYMENT = "card"
PAY_ON_DELIVERY = "on_delivery"

# Delivery times in days, used to work out when an order is ready.
DELIVERY_DAYS = {HOME_DELIVERY: 2, LIBRARY_PICKUP: 1}

DELIVERY_LABELS = {
    HOME_DELIVERY: "home delivery",
    LIBRARY_PICKUP: "pick up at Sapientia Library",
}

PAYMENT_LABELS = {
    CARD_PAYMENT: "card payment",
    PAY_ON_DELIVERY: "payment on delivery",
}


class Order:
    """A bookstore order. While the member is still shopping it is the cart.

    The cart has no number or date yet; place_order() fills them in.
    items is a dictionary like {"B001-H": 2} (store item id: quantity).
    """

    def __init__(self, username, order_id="", order_date=None,
                 delivery="", payment="", total=0.0):
        self.order_id = order_id
        self.username = username
        self.order_date = order_date
        self.delivery = delivery
        self.payment = payment
        self.total = total
        self.items = {}

    def add_item(self, item_id, quantity):
        """Add copies of an item, merging with copies already in the order."""
        self.items[item_id] = self.items.get(item_id, 0) + quantity

    def remove_item(self, item_id):
        """Remove an item from the order completely."""
        if item_id in self.items:
            del self.items[item_id]

    def quantity_of(self, item_id):
        """Return how many copies of an item are in the order."""
        return self.items.get(item_id, 0)

    def total_quantity(self):
        """Return the number of books in the order (all copies counted)."""
        total = 0
        for quantity in self.items.values():
            total += quantity
        return total

    def is_empty(self):
        """Return True if nothing has been added yet."""
        return len(self.items) == 0

    def ready_date(self):
        """Return the date on which the order arrives."""
        return self.order_date + timedelta(days=DELIVERY_DAYS[self.delivery])

    def status_text(self, today):
        """Return a one-line status: the day the order can be picked up."""
        payment = PAYMENT_LABELS.get(self.payment, self.payment)
        ready = self.ready_date()
        if self.delivery == LIBRARY_PICKUP:
            if today < ready:
                return f"Ready for pickup on {format_date(ready)} - {payment}"
            return f"Ready for pickup at Sapientia Library - {payment}"
        return f"Arrives on {format_date(ready)} - {payment}"

    def items_to_text(self):
        """Return the items as text for the CSV file, e.g. "B001-Hx2"."""
        parts = []
        for item_id, quantity in self.items.items():
            parts.append(f"{item_id}x{quantity}")
        return ";".join(parts)

    def load_items_from_text(self, text):
        """Fill the items from the CSV form created by items_to_text()."""
        for part in text.split(";"):
            if part == "":
                continue
            # Split at the last "x", so the item id itself may contain one.
            item_id, quantity = part.rsplit("x", 1)
            self.add_item(item_id, int(quantity))

    def to_row(self):
        """Return the order as a dictionary for the CSV file."""
        return {
            "order_id": self.order_id,
            "username": self.username,
            "order_date": date_to_text(self.order_date),
            "delivery": self.delivery,
            "payment": self.payment,
            "items": self.items_to_text(),
            "total": f"{self.total:.2f}",
        }

    def __str__(self):
        return (f"Order {self.order_id}: {self.total_quantity()} book(s), "
                f"€{self.total:.2f}")
