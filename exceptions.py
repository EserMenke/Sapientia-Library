"""Custom errors for Sapientia Library.

Everything that can normally go wrong (wrong password, no free copy,
empty cart...) is a subclass of LibraryError, so the menus can catch
all of them with one "except LibraryError" and show a friendly message.
"""


class LibraryError(Exception):
    """Base class for the errors a user can run into.

    message says what went wrong, and the optional hint tells the user
    what to do next.
    """

    def __init__(self, message, hint=""):
        super().__init__(message)
        self.message = message
        self.hint = hint

    def has_hint(self):
        """Return True if the error carries advice for the user."""
        return self.hint != ""

    def __str__(self):
        return self.message


class AuthenticationError(LibraryError):
    """Raised when a username/password combination is wrong."""

    def __init__(self):
        super().__init__(
            "Wrong username or password.",
            "Check your spelling or register a new account.",
        )


class RegistrationError(LibraryError):
    """Raised when a new account cannot be created."""

    def __init__(self, reason):
        super().__init__(f"Registration failed: {reason}")
        self.reason = reason


class NotFoundError(LibraryError):
    """Raised when a member, book or order cannot be found."""

    def __init__(self, kind, key):
        super().__init__(f"{kind} '{key}' was not found.")
        self.kind = kind
        self.key = key


class BookNotAvailableError(LibraryError):
    """Raised when no loanable copy of a book is free."""

    def __init__(self, title, next_due=None):
        hint = ""
        if next_due is not None:
            due_text = next_due.strftime("%d/%m/%Y")
            hint = f"The next copy is due back on {due_text}."
        super().__init__(f"No loanable copy of '{title}' is available.", hint)
        self.title = title
        self.next_due = next_due


class AlreadyBorrowedError(LibraryError):
    """Raised when a member tries to borrow a second copy of a book."""

    def __init__(self, username, title):
        super().__init__(f"{username} already has a copy of '{title}'.")
        self.username = username
        self.title = title


class OverdueLoanError(LibraryError):
    """Raised when a member with overdue books tries to borrow."""

    def __init__(self, username, overdue_titles):
        count = len(overdue_titles)
        titles = ", ".join(overdue_titles)
        super().__init__(
            f"{username} has {count} overdue book(s): {titles}",
            "Overdue books must be returned to the library first.",
        )
        self.username = username
        self.overdue_titles = overdue_titles


class BorrowLimitError(LibraryError):
    """Raised when a member has no borrowing right left."""

    def __init__(self, username, limit, active_count, locked_count):
        hint = f"Active loans: {active_count}, locked rights: {locked_count}."
        if locked_count > 0:
            hint += (" Locked rights come from late returns"
                     " and free up after 14 days.")
        super().__init__(
            f"{username} has reached the borrowing limit of {limit} books.",
            hint,
        )
        self.limit = limit
        self.active_count = active_count
        self.locked_count = locked_count


class OutOfStockError(LibraryError):
    """Raised when the bookstore cannot supply the requested quantity."""

    def __init__(self, title, requested, available):
        if available == 0:
            message = f"'{title}' is sold out."
        else:
            message = (
                f"Only {available} copy/copies of '{title}' left, "
                f"but {requested} requested."
            )
        super().__init__(message)
        self.title = title
        self.requested = requested
        self.available = available


class EmptyCartError(LibraryError):
    """Raised when a member tries to check out an empty cart."""

    def __init__(self):
        super().__init__("Your cart is empty.",
                         "Add some books before checking out.")


class DataFileError(LibraryError):
    """Raised when a data file is missing or cannot be read/written."""

    def __init__(self, filename, reason):
        super().__init__(
            f"Problem with data file '{filename}': {reason}",
            "Make sure the 'data' folder is next to main.py.",
        )
        self.filename = filename
        self.reason = reason
