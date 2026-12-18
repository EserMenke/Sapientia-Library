"""Tests for the main rules of the library and the bookstore.

Each test works on a few small data files in a temporary folder, so
the real files in data/ are never touched. The dates are fixed in the
tests, so the results do not depend on the current day.
"""

import tempfile
import unittest
from datetime import date, timedelta

import dates
import file_manager
from exceptions import (
    AlreadyBorrowedError,
    AuthenticationError,
    BookNotAvailableError,
    BorrowLimitError,
    OutOfStockError,
    OverdueLoanError,
    RegistrationError,
)
from models.loan import Loan
from models.order import Order
from models.person import Person
from services.bookstore import Bookstore
from services.library import LOAN_FIELDS, USER_FIELDS, Library

DAY = date(2026, 1, 5)
TITLES = ["The Hobbit", "Dune", "Emma", "1984"]


def days_after(number):
    """Return the date that is the given number of days after DAY."""
    return DAY + timedelta(days=number)


def on_sale(book_id, cover):
    """Return the sale flag of a test stock row."""
    if book_id == "B001" or (book_id == "B003" and cover == "hardcover"):
        return "yes"
    return "no"


def write_test_data(folder):
    """Create four books with 3 paperback + 3 hardcover copies each."""
    users = [
        {"username": "anna", "role": "member",
         "password_hash": Person.hash_password("pass1")},
        {"username": "staff", "role": "librarian",
         "password_hash": Person.hash_password("pass2")},
        {"username": "other", "role": "librarian",
         "password_hash": Person.hash_password("pass3")},
    ]
    books = []
    copies = []
    stock = []
    for number, title in enumerate(TITLES, start=1):
        book_id = f"B{number:03d}"
        books.append({"book_id": book_id, "title": title,
                      "author": "Someone", "year": 2000})
        for letter, cover in (("P", "paperback"), ("H", "hardcover")):
            for copy_number in range(1, 4):
                copies.append({"copy_id": f"{book_id}-{letter}{copy_number}",
                               "book_id": book_id, "cover_type": cover,
                               "loanable": "yes"})
        # B001 is on sale, B003 only as a hardcover. B004 has only two
        # copies of each cover type.
        for cover in ("paperback", "hardcover"):
            price = "10.00" if cover == "paperback" else "15.00"
            stock.append({"book_id": book_id, "cover_type": cover,
                          "price": price,
                          "stock": 2 if book_id == "B004" else 20,
                          "on_sale": on_sale(book_id, cover)})

    file_manager.write_rows("users.csv", USER_FIELDS, users, folder)
    file_manager.write_rows("books.csv",
                            ["book_id", "title", "author", "year"],
                            books, folder)
    file_manager.write_rows("copies.csv",
                            ["copy_id", "book_id", "cover_type", "loanable"],
                            copies, folder)
    file_manager.write_rows("loans.csv", LOAN_FIELDS, [], folder)
    file_manager.write_rows("store_stock.csv",
                            ["book_id", "cover_type", "price", "stock",
                             "on_sale"],
                            stock, folder)
    file_manager.write_rows("orders.csv",
                            ["order_id", "username", "order_date",
                             "delivery", "payment", "items", "total"],
                            [], folder)
    file_manager.write_rows("restock.csv",
                            ["book_id", "librarian", "request_date"],
                            [], folder)


class LibraryTestCase(unittest.TestCase):
    """Creates a fresh library from temporary files before every test."""

    def setUp(self):
        self.temp_folder = tempfile.TemporaryDirectory()
        folder = self.temp_folder.name
        write_test_data(folder)
        self.library = Library(folder)
        self.library.load()
        self.bookstore = Bookstore(self.library, folder)
        self.bookstore.load()
        self.member = self.library.get_member("anna")

    def tearDown(self):
        self.temp_folder.cleanup()

    def book(self, book_id):
        """Return a test book by its id."""
        return self.library.books[book_id]

    def borrow(self, book_id, day, cover_type="paperback"):
        """Let the test member borrow a book on the given day."""
        return self.library.borrow_book(self.member, self.book(book_id),
                                        cover_type, day)


class TestAccounts(LibraryTestCase):

    def test_login_with_correct_password(self):
        user = self.library.login("staff", "pass2")
        self.assertTrue(user.is_librarian())

    def test_login_with_wrong_password(self):
        with self.assertRaises(AuthenticationError):
            self.library.login("anna", "wrong")

    def test_register_rejects_bad_data(self):
        register = self.library.register_member
        with self.assertRaises(RegistrationError):
            register("anna", "abcd", "abcd")        # name already taken
        with self.assertRaises(RegistrationError):
            register("new,user", "abcd", "abcd")    # comma in the name
        with self.assertRaises(RegistrationError):
            register("newuser", "abcd", "abce")     # passwords differ

    def test_usernames_ignore_upper_and_lower_case(self):
        with self.assertRaises(RegistrationError):
            self.library.register_member("Anna", "abcd", "abcd")
        self.assertIs(self.library.login("ANNA", "pass1"), self.member)
        self.assertIs(self.library.get_member("Anna"), self.member)

    def test_registered_member_is_saved(self):
        self.library.register_member("newuser", "abcd", "abcd")
        reloaded = Library(self.temp_folder.name)
        reloaded.load()
        user = reloaded.login("newuser", "abcd")
        self.assertEqual(user.username, "newuser")


class TestCatalogue(LibraryTestCase):

    def test_leading_article_is_ignored(self):
        self.assertEqual(self.book("B001").index_letter(), "H")

    def test_numbers_go_to_others(self):
        others = self.library.books_by_letter("Others")
        self.assertEqual([book.title for book in others], ["1984"])


class TestLoans(LibraryTestCase):

    def test_borrow_chosen_cover_type(self):
        loan = self.borrow("B001", DAY, "hardcover")
        self.assertEqual(loan.copy.cover_type, "hardcover")
        self.assertEqual(loan.due_date, days_after(14))

    def test_limit_of_three_books(self):
        for book_id in ("B001", "B002", "B003"):
            self.borrow(book_id, DAY)
        with self.assertRaises(BorrowLimitError):
            self.borrow("B004", DAY)

    def test_same_book_twice_is_refused(self):
        self.borrow("B001", DAY)
        with self.assertRaises(AlreadyBorrowedError):
            self.borrow("B001", DAY, "hardcover")

    def test_overdue_book_blocks_borrowing(self):
        self.borrow("B001", DAY)
        with self.assertRaises(OverdueLoanError):
            self.borrow("B002", days_after(20))

    def test_overdue_book_shows_blocked_rights(self):
        self.borrow("B001", DAY)
        self.assertEqual(self.member.rights_left_text(DAY), "2")
        self.assertEqual(self.member.rights_left_text(days_after(20)),
                         "0 (blocked)")

    def test_no_free_copy(self):
        book = self.book("B002")
        # Pretend that other members borrowed all six copies.
        for copy in book.loanable_copies():
            copy.current_loan = Loan("L9999", copy.copy_id, "someone",
                                     DAY, days_after(14))
        with self.assertRaises(BookNotAvailableError):
            self.borrow("B002", DAY)
        self.assertIn(book, self.library.books_needing_restock())

    def test_late_return_locks_one_right_for_14_days(self):
        loan = self.borrow("B001", DAY)
        self.assertTrue(self.library.return_loan(loan, days_after(20)))
        self.assertEqual(self.member.rights_left(days_after(20)), 2)
        self.assertEqual(self.member.rights_left(days_after(33)), 2)
        self.assertEqual(self.member.rights_left(days_after(34)), 3)

    def test_simulated_today_is_used_for_loans_and_orders(self):
        # No date is passed in, so both have to use SIMULATED_TODAY.
        dates.SIMULATED_TODAY = DAY
        try:
            loan = self.library.borrow_book(self.member, self.book("B001"),
                                            "paperback")
            self.assertEqual(loan.loan_date, DAY)
            self.assertEqual(loan.due_date, days_after(14))

            cart = Order("anna")
            self.bookstore.add_to_cart(cart, "B002-P", 1)
            order = self.bookstore.place_order(cart, "pickup", "on_delivery")
            self.assertEqual(order.order_date, DAY)
            self.assertEqual(order.ready_date(), days_after(1))
        finally:
            dates.SIMULATED_TODAY = None

    def test_restock_order_is_shared_by_librarians(self):
        book = self.book("B002")
        for copy in book.loanable_copies():
            copy.current_loan = Loan("L9999", copy.copy_id, "someone",
                                     DAY, days_after(14))
        staff = self.library.login("staff", "pass2")
        other = self.library.login("other", "pass3")
        self.assertEqual(staff.restock_label(self.library, book),
                         "-> Restock")
        staff.request_restock(self.library, book)
        message = other.request_restock(self.library, book)
        self.assertIn("already on delivery", message)
        self.assertEqual(other.restock_label(self.library, book),
                         "(on delivery)")

    def test_restock_order_ends_when_a_copy_comes_back(self):
        loans = []
        for cover in ("paperback", "hardcover"):
            for number in range(3):
                member = self.library.register_member(
                    f"user{cover[0]}{number}", "abcd", "abcd")
                loans.append(self.library.borrow_book(
                    member, self.book("B002"), cover, DAY))
        staff = self.library.login("staff", "pass2")
        staff.request_restock(self.library, self.book("B002"))
        # The order is saved, so it is still there after a restart.
        reloaded = Library(self.temp_folder.name)
        reloaded.load()
        self.assertIn("B002", reloaded.restock_requests)
        self.library.return_loan(loans[0], days_after(3))
        self.assertIsNone(self.library.restock_request_for(self.book("B002")))

    def test_return_on_time_gives_no_lock(self):
        loan = self.borrow("B001", DAY)
        self.assertFalse(self.library.return_loan(loan, days_after(14)))
        self.assertEqual(self.member.rights_left(days_after(14)), 3)

    def test_three_late_returns_block_everything(self):
        for book_id in ("B001", "B002", "B003"):
            loan = self.borrow(book_id, DAY)
            self.library.return_loan(loan, days_after(15))
        with self.assertRaises(BorrowLimitError):
            self.borrow("B004", days_after(16))

    def test_overdue_list_starts_with_oldest_loan(self):
        self.borrow("B002", days_after(2))
        self.borrow("B001", DAY)
        overdue = self.library.overdue_loans(days_after(30))
        self.assertEqual([loan.book_title() for loan in overdue],
                         ["The Hobbit", "Dune"])

    def test_search_active_loans_by_title(self):
        self.borrow("B001", DAY)
        self.borrow("B002", DAY)
        found = self.library.search_active_loans("hob")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].book_title(), "The Hobbit")


class TestBookstore(LibraryTestCase):

    def test_volume_discount_tiers(self):
        self.assertEqual(self.bookstore.tier_rate(2), 0.0)
        self.assertEqual(self.bookstore.tier_rate(3), 0.10)
        self.assertEqual(self.bookstore.tier_rate(5), 0.15)
        self.assertEqual(self.bookstore.tier_rate(12), 0.20)

    def test_sale_and_volume_discount_together(self):
        cart = Order("anna")
        self.bookstore.add_to_cart(cart, "B001-P", 1)  # sale: 10.00 -> 8.00
        self.bookstore.add_to_cart(cart, "B002-P", 2)  # 2 x 10.00
        totals = self.bookstore.calculate_totals(cart)
        self.assertEqual(totals["after_sale"], 28.00)
        self.assertEqual(totals["tier_rate"], 0.10)   # 3 books
        self.assertEqual(totals["total"], 25.20)

    def test_totals_add_up_to_the_cent(self):
        # 3 x 11.95 makes the volume discount 3.585, which must not be
        # rounded one way on the screen and another way in the total.
        self.bookstore.get_item("B002-P").price = 11.95
        cart = Order("anna")
        self.bookstore.add_to_cart(cart, "B002-P", 3)
        totals = self.bookstore.calculate_totals(cart)
        shown = (totals["full_price"] - totals["sale_savings"]
                 - totals["tier_savings"])
        self.assertAlmostEqual(shown, totals["total"])

    def test_sale_can_be_on_one_cover_type(self):
        self.assertEqual(self.bookstore.get_item("B003-P").unit_price(), 10.0)
        self.assertEqual(self.bookstore.get_item("B003-H").unit_price(), 12.0)

    def test_prices_by_cover_type(self):
        self.assertEqual(self.bookstore.get_item("B002-P").unit_price(), 10.0)
        self.assertEqual(self.bookstore.get_item("B002-H").unit_price(), 15.0)
        # On sale: 20% off both cover types.
        self.assertEqual(self.bookstore.get_item("B001-H").unit_price(), 12.0)

    def test_out_of_stock(self):
        cart = Order("anna")
        self.bookstore.add_to_cart(cart, "B004-P", 2)
        with self.assertRaises(OutOfStockError):
            self.bookstore.add_to_cart(cart, "B004-P", 1)
        # The hardcover stock is separate, so it can still be bought.
        self.bookstore.add_to_cart(cart, "B004-H", 1)

    def test_place_order_reduces_stock(self):
        cart = Order("anna")
        self.bookstore.add_to_cart(cart, "B002-P", 3)
        order = self.bookstore.place_order(cart, "pickup", "on_delivery",
                                           DAY)
        self.assertEqual(self.bookstore.get_item("B002-P").stock, 17)
        self.assertEqual(self.bookstore.get_item("B002-H").stock, 20)
        self.assertEqual(order.ready_date(), days_after(1))

    def test_order_numbers(self):
        cart = Order("anna")
        self.bookstore.add_to_cart(cart, "B002-P", 1)
        order = self.bookstore.place_order(cart, "pickup", "on_delivery",
                                           DAY)
        self.assertEqual(order.order_id, "#001")
        # After #999 the number just gets a fourth digit.
        order.order_id = "#999"
        self.assertEqual(self.bookstore._next_order_id(), "#1000")


if __name__ == "__main__":
    unittest.main()
