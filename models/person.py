"""People who can log in: library members and librarians."""

import hashlib

from dates import format_date
from exceptions import BorrowLimitError, OverdueLoanError


class Person:
    """Base class for every user account. Only the password hash is stored."""

    role = "person"

    def __init__(self, username, password_hash):
        self.username = username
        self.password_hash = password_hash

    @staticmethod
    def hash_password(password):
        """Return the SHA-256 hash of a password as hexadecimal text."""
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def check_password(self, password):
        """Return True if the given password belongs to this account."""
        return self.hash_password(password) == self.password_hash

    def is_librarian(self):
        """Return True for staff accounts."""
        return False

    def welcome_message(self):
        """Return the greeting shown after logging in."""
        return f"Welcome, {self.username}!"

    def to_row(self):
        """Return the account as a dictionary for the CSV file."""
        return {
            "username": self.username,
            "password_hash": self.password_hash,
            "role": self.role,
        }

    def __str__(self):
        return f"{self.username} ({self.role})"


class Member(Person):
    """A library member who can borrow books and order from the bookstore."""

    role = "member"
    MAX_LOANS = 3

    def __init__(self, username, password_hash):
        super().__init__(username, password_hash)
        # Every loan of this member, both active and returned ones.
        self.loans = []

    def welcome_message(self):
        """Return the greeting shown after logging in."""
        return f"Welcome to Sapientia Library, {self.username}!"

    def add_loan(self, loan):
        """Remember a loan that belongs to this member."""
        self.loans.append(loan)

    def active_loans(self):
        """Return the loans that have not been returned yet."""
        result = []
        for loan in self.loans:
            if loan.is_active():
                result.append(loan)
        return result

    def overdue_loans(self, today):
        """Return the active loans that are past their due date."""
        result = []
        for loan in self.loans:
            if loan.is_overdue(today):
                result.append(loan)
        return result

    def active_locks(self, today):
        """Return the returned-late loans that still lock a right."""
        result = []
        for loan in self.loans:
            if loan.lock_is_active(today):
                result.append(loan)
        return result

    def rights_left(self, today):
        """Return how many more books the member may borrow now."""
        used = len(self.active_loans()) + len(self.active_locks(today))
        return max(0, self.MAX_LOANS - used)

    def rights_left_text(self, today):
        """Return the borrowing rights left as text for the menus.

        With an overdue book this is "0 (blocked)", because the member
        cannot borrow anything until it is returned.
        """
        if self.overdue_loans(today):
            return "0 (blocked)"
        return str(self.rights_left(today))

    def has_copy_of(self, book):
        """Return True if the member currently holds a copy of the book."""
        for loan in self.active_loans():
            if loan.copy is not None and loan.copy.book is book:
                return True
        return False

    def check_can_borrow(self, today):
        """Raise an error if the member is not allowed to borrow right now.

        OverdueLoanError for an overdue book, BorrowLimitError when no
        borrowing right is left.
        """
        overdue = self.overdue_loans(today)
        if overdue:
            titles = []
            for loan in overdue:
                titles.append(loan.book_title())
            raise OverdueLoanError(self.username, titles)
        if self.rights_left(today) == 0:
            raise BorrowLimitError(
                self.username,
                self.MAX_LOANS,
                len(self.active_loans()),
                len(self.active_locks(today)),
            )


class Librarian(Person):
    """A staff member who manages loans, returns and restocking."""

    role = "librarian"

    def is_librarian(self):
        """Return True for staff accounts."""
        return True

    def welcome_message(self):
        """Return the greeting shown after logging in."""
        return f"Logged in as librarian {self.username}."

    def restock_label(self, library, book):
        """Return the note shown next to a book in the restock list."""
        if library.restock_request_for(book) is not None:
            return "(on delivery)"
        return "-> Restock"

    def request_restock(self, library, book):
        """Send a (simulated) order to the supplier and return a message.

        The requests are shared by all librarians, so a book that another
        librarian already ordered is not ordered again.
        """
        request = library.restock_request_for(book)
        if request is not None:
            username, request_date = request
            return (f"'{book.title}' is already on delivery "
                    f"(ordered by {username} on {format_date(request_date)}).")
        library.add_restock_request(book, self.username)
        return f"Order sent to supplier: new copies of '{book.title}'."
