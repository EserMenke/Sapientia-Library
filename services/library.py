"""The Library service: accounts, catalogue, loans and returns."""

from datetime import timedelta

import dates
import file_manager
from exceptions import (
    AlreadyBorrowedError,
    AuthenticationError,
    BookNotAvailableError,
    NotFoundError,
    RegistrationError,
)
from models.book import OTHERS, Book, BookCopy
from models.loan import LOAN_PERIOD_DAYS, Loan
from models.person import Librarian, Member, Person

USERS_FILE = "users.csv"
BOOKS_FILE = "books.csv"
COPIES_FILE = "copies.csv"
LOANS_FILE = "loans.csv"
RESTOCK_FILE = "restock.csv"

USER_FIELDS = ["username", "password_hash", "role"]
LOAN_FIELDS = ["loan_id", "copy_id", "username", "loan_date",
               "due_date", "return_date", "lock_until"]
RESTOCK_FIELDS = ["book_id", "librarian", "request_date"]

# Besides letters and digits, usernames may only use these characters.
# No spaces, because the login screen reads "username password" from a
# single line, and commas or quotes could mess up the CSV file.
USERNAME_EXTRA_CHARS = "_.-"


def get_today(today=None):
    """Return the date given by a test, or else the program's today.

    Dates come from current_date() instead of being written into the
    code, since nobody knows when the program will be opened. The tests
    pass their own date so they can check the rules on specific days.
    """
    if today is None:
        return dates.current_date()
    return today


class Library:
    """Keeps all users, books, copies and loans and applies the rules."""

    def __init__(self, data_folder=file_manager.DATA_FOLDER):
        self.data_folder = data_folder
        # Keys are lower case, so "Alice" and "alice" are the same account.
        self.users = {}    # username in lower case -> Member or Librarian
        self.books = {}    # book_id -> Book
        self.copies = {}   # copy_id -> BookCopy
        self.loans = []    # every Loan, active and returned
        # Restock orders on their way: book_id -> (librarian, request date).
        # They are shared by all librarians and saved to a file.
        self.restock_requests = {}

    # Loading and saving

    def load(self):
        """Read every library data file and link the objects together."""
        self._load_users()
        self._load_books()
        self._load_copies()
        self._load_loans()
        self._load_restock_requests()

    def _load_users(self):
        for row in file_manager.read_rows(USERS_FILE, self.data_folder):
            if row["role"] == "librarian":
                user = Librarian(row["username"], row["password_hash"])
            else:
                user = Member(row["username"], row["password_hash"])
            self.users[user.username.lower()] = user

    def _load_books(self):
        for row in file_manager.read_rows(BOOKS_FILE, self.data_folder):
            book = Book(row["book_id"], row["title"], row["author"],
                        int(row["year"]))
            self.books[book.book_id] = book

    def _load_copies(self):
        for row in file_manager.read_rows(COPIES_FILE, self.data_folder):
            book = self.books.get(row["book_id"])
            if book is None:
                print(f"Warning: copy {row['copy_id']} belongs to "
                      "an unknown book, skipped.")
                continue
            copy = BookCopy(row["copy_id"], row["book_id"], row["cover_type"],
                            row["loanable"] == "yes")
            book.add_copy(copy)
            self.copies[copy.copy_id] = copy

    def _load_loans(self):
        for row in file_manager.read_rows(LOANS_FILE, self.data_folder):
            try:
                loan = Loan(
                    row["loan_id"],
                    row["copy_id"],
                    row["username"],
                    dates.parse_date(row["loan_date"]),
                    dates.parse_date(row["due_date"]),
                    dates.parse_date(row["return_date"]),
                    dates.parse_date(row["lock_until"]),
                )
            except ValueError:
                # A broken date should not stop the whole program.
                print(f"Warning: loan {row['loan_id']} has an invalid "
                      "date, skipped.")
                continue
            self._link_loan(loan)

    def _load_restock_requests(self):
        for row in file_manager.read_rows(RESTOCK_FILE, self.data_folder):
            book = self.books.get(row["book_id"])
            # A book with a free copy again no longer needs its order.
            if book is not None and book.all_loanable_out():
                request_date = dates.parse_date(row["request_date"])
                self.restock_requests[book.book_id] = (row["librarian"],
                                                       request_date)

    def _link_loan(self, loan):
        """Connect a loan with its copy and member and remember it."""
        copy = self.copies.get(loan.copy_id)
        member = self.users.get(loan.username.lower())
        if copy is None or not isinstance(member, Member):
            print(f"Warning: loan {loan.loan_id} refers to unknown data, "
                  "skipped.")
            return
        loan.copy = copy
        if loan.is_active():
            copy.current_loan = loan
        member.add_loan(loan)
        self.loans.append(loan)

    def save_loans(self):
        """Write all loans back to the loans file."""
        rows = []
        for loan in self.loans:
            rows.append(loan.to_row())
        file_manager.write_rows(LOANS_FILE, LOAN_FIELDS, rows,
                                self.data_folder)

    # Accounts

    def login(self, username, password):
        """Return the user if the username and password are right.

        Raises AuthenticationError otherwise.
        """
        user = self.users.get(username.lower())
        if user is None or not user.check_password(password):
            raise AuthenticationError()
        return user

    def validate_new_account(self, username, password, password_again):
        """Check the registration data and raise RegistrationError if bad."""
        if username.lower() in self.users:
            raise RegistrationError("this username is already taken.")
        if len(username) < 3 or len(username) > 20:
            raise RegistrationError(
                "the username must be 3-20 characters long.")
        for char in username:
            # isascii() keeps out letters such as "ü" or "ş".
            is_plain = char.isascii() and char.isalnum()
            if not is_plain and char not in USERNAME_EXTRA_CHARS:
                raise RegistrationError(
                    "the username may only contain letters, digits and _ . -")
        if len(password) < 4:
            raise RegistrationError(
                "the password must be at least 4 characters long.")
        if not password.isprintable():
            raise RegistrationError(
                "the password contains invalid characters.")
        if password != password_again:
            raise RegistrationError("the two passwords do not match.")

    def register_member(self, username, password, password_again):
        """Create, save and return a new Member account."""
        self.validate_new_account(username, password, password_again)
        member = Member(username, Person.hash_password(password))
        self.users[username.lower()] = member
        file_manager.append_row(USERS_FILE, USER_FIELDS, member.to_row(),
                                self.data_folder)
        return member

    def get_member(self, username):
        """Return the member with this username, or raise NotFoundError."""
        user = self.users.get(username.lower())
        if not isinstance(user, Member):
            raise NotFoundError("Member", username)
        return user

    # Catalogue

    def sorted_books(self, books=None):
        """Return books sorted by title, ignoring leading articles."""
        if books is None:
            books = list(self.books.values())
        return sorted(books, key=Book.sort_title)

    def letter_groups(self):
        """Return a dictionary {group: number of books} for the browse menu."""
        groups = {}
        for book in self.books.values():
            letter = book.index_letter()
            groups[letter] = groups.get(letter, 0) + 1
        return groups

    def books_by_letter(self, letter):
        """Return the sorted books of one group ("A".."Z" or Others)."""
        if letter.lower() == OTHERS.lower():
            letter = OTHERS
        else:
            letter = letter.upper()
        result = []
        for book in self.books.values():
            if book.index_letter() == letter:
                result.append(book)
        return self.sorted_books(result)

    def search_books(self, query):
        """Return the sorted books whose title or author contains the query."""
        result = []
        for book in self.books.values():
            if book.matches(query):
                result.append(book)
        return self.sorted_books(result)

    def books_needing_restock(self):
        """Return borrowable books whose loanable copies are all on loan."""
        result = []
        for book in self.books.values():
            if book.all_loanable_out():
                result.append(book)
        return self.sorted_books(result)

    def restock_request_for(self, book):
        """Return (librarian, date) of the book's restock order, or None."""
        return self.restock_requests.get(book.book_id)

    def add_restock_request(self, book, username, today=None):
        """Save a new restock order for the book."""
        today = get_today(today)
        self.restock_requests[book.book_id] = (username, today)
        rows = []
        for book_id in self.restock_requests:
            librarian, request_date = self.restock_requests[book_id]
            rows.append({"book_id": book_id, "librarian": librarian,
                         "request_date": dates.date_to_text(request_date)})
        file_manager.write_rows(RESTOCK_FILE, RESTOCK_FIELDS, rows,
                                self.data_folder)

    # Loans

    def available_cover_types(self, book):
        """Return the cover types that have at least one free copy."""
        types = []
        for copy in book.available_copies():
            if copy.cover_type not in types:
                types.append(copy.cover_type)
        return types

    def check_loan(self, member, book, today=None):
        """Check all borrowing rules without changing anything.

        Raises the matching error if the member cannot borrow, already has
        this book, or no copy is free.
        """
        today = get_today(today)
        member.check_can_borrow(today)
        if member.has_copy_of(book):
            raise AlreadyBorrowedError(member.username, book.title)
        if len(book.available_copies()) == 0:
            raise BookNotAvailableError(book.title, book.next_due_date())

    def borrow_book(self, member, book, cover_type, today=None):
        """Lend the first free copy of the chosen type and return the Loan."""
        today = get_today(today)
        self.check_loan(member, book, today)
        free_copies = book.available_copies(cover_type)
        if len(free_copies) == 0:
            raise BookNotAvailableError(book.title,
                                        book.next_due_date(cover_type))
        loan = Loan(
            self._next_loan_id(),
            free_copies[0].copy_id,
            member.username,
            today,
            today + timedelta(days=LOAN_PERIOD_DAYS),
        )
        self._link_loan(loan)
        self.save_loans()
        return loan

    def return_loan(self, loan, today=None):
        """Register a returned copy. Returns True if it came back late."""
        today = get_today(today)
        was_late = loan.mark_returned(today)
        loan.copy.current_loan = None
        self.save_loans()
        # A copy is back on the shelf, so a restock order for the book is
        # not needed any more. It also drops out of the file the next time
        # the file is written.
        book = loan.copy.book
        if not book.all_loanable_out():
            self.restock_requests.pop(book.book_id, None)
        return was_late

    def active_loans(self):
        """Return every loan that is still out, sorted by due date."""
        result = []
        for loan in self.loans:
            if loan.is_active():
                result.append(loan)
        return sorted(result, key=lambda loan: loan.due_date)

    def overdue_loans(self, today=None):
        """Return the overdue loans, the ones borrowed longest ago first."""
        today = get_today(today)
        result = []
        for loan in self.loans:
            if loan.is_overdue(today):
                result.append(loan)
        return sorted(result, key=lambda loan: loan.loan_date)

    def active_locks(self, today=None):
        """Return the locks from late returns that are still running.

        The lock that ends soonest comes first.
        """
        today = get_today(today)
        result = []
        for loan in self.loans:
            if loan.lock_is_active(today):
                result.append(loan)
        return sorted(result, key=lambda loan: loan.lock_until)

    def search_active_loans(self, text):
        """Return the active loans whose book title contains the text."""
        text = text.lower()
        result = []
        for loan in self.active_loans():
            if text in loan.book_title().lower():
                result.append(loan)
        return result

    def _next_loan_id(self):
        """Return the next free loan id, e.g. "L0007"."""
        highest = 0
        for loan in self.loans:
            number = int(loan.loan_id[1:])
            if number > highest:
                highest = number
        return f"L{highest + 1:04d}"
