"""Books of the library catalogue and their physical copies."""

PAPERBACK = "paperback"
HARDCOVER = "hardcover"
LIMITED = "limited"

# Only these two cover types can ever be taken home.
LOANABLE_TYPES = (PAPERBACK, HARDCOVER)

# Leading articles are ignored when sorting, like in a real library:
# "The Hobbit" is filed under H, not under T.
ARTICLES = ("the ", "a ", "an ")

# Group name for titles that do not start with a letter (e.g. "1984").
OTHERS = "Others"


class BookCopy:
    """One physical copy of a book.

    copy_id looks like "B001-P1": book B001, paperback copy 1. loanable
    is False for reading copies and limited editions. current_loan is the
    loan that has the copy right now, or None if it is on the shelf.
    """

    def __init__(self, copy_id, book_id, cover_type, loanable):
        self.copy_id = copy_id
        self.book_id = book_id
        self.cover_type = cover_type
        self.loanable = loanable
        self.book = None
        self.current_loan = None

    def is_on_loan(self):
        """Return True if somebody has borrowed this copy."""
        return self.current_loan is not None

    def is_available(self):
        """Return True if this copy can be borrowed right now."""
        return self.loanable and not self.is_on_loan()

    def due_date(self):
        """Return the due date of the current loan, or None."""
        if self.current_loan is None:
            return None
        return self.current_loan.due_date

    def label(self):
        """Return a readable description of the copy type."""
        if self.cover_type == LIMITED:
            return "Limited edition"
        if not self.loanable:
            return f"Reading copy ({self.cover_type})"
        return self.cover_type.capitalize()

    def to_row(self):
        """Return the copy as a dictionary for the CSV file."""
        return {
            "copy_id": self.copy_id,
            "book_id": self.book_id,
            "cover_type": self.cover_type,
            "loanable": "yes" if self.loanable else "no",
        }

    def __str__(self):
        return f"{self.copy_id} ({self.label()})"


class Book:
    """A title in the catalogue together with all of its copies."""

    def __init__(self, book_id, title, author, year):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.year = year
        self.copies = []

    def add_copy(self, copy):
        """Attach a BookCopy to this book."""
        copy.book = self
        self.copies.append(copy)

    def sort_title(self):
        """Return the title in lower case without a leading article."""
        title = self.title.lower()
        for article in ARTICLES:
            if title.startswith(article):
                return title[len(article):]
        return title

    def index_letter(self):
        """Return the catalogue group of the book: "A".."Z" or "Others"."""
        first = self.sort_title()[0].upper()
        if "A" <= first <= "Z":
            return first
        return OTHERS

    def matches(self, query):
        """Return True if the query appears in the title or author."""
        query = query.lower()
        return query in self.title.lower() or query in self.author.lower()

    def loanable_copies(self, cover_type=None):
        """Return the copies that can be taken home (optionally one type)."""
        result = []
        for copy in self.copies:
            if not copy.loanable:
                continue
            if cover_type is None or copy.cover_type == cover_type:
                result.append(copy)
        return result

    def available_copies(self, cover_type=None):
        """Return the loanable copies that are currently on the shelf."""
        result = []
        for copy in self.loanable_copies(cover_type):
            if copy.is_available():
                result.append(copy)
        return result

    def library_only_copies(self):
        """Return reading copies and limited editions."""
        result = []
        for copy in self.copies:
            if not copy.loanable:
                result.append(copy)
        return result

    def can_be_borrowed(self):
        """Return False for rare books that only exist as a limited copy."""
        return len(self.loanable_copies()) > 0

    def all_loanable_out(self):
        """Return True if every loanable copy is on loan (restock needed)."""
        return self.can_be_borrowed() and len(self.available_copies()) == 0

    def next_due_date(self, cover_type=None):
        """Return the earliest due date among the borrowed copies, or None."""
        earliest = None
        for copy in self.loanable_copies(cover_type):
            due = copy.due_date()
            if due is not None and (earliest is None or due < earliest):
                earliest = due
        return earliest

    def availability_text(self):
        """Return a short status used in catalogue lists."""
        if not self.can_be_borrowed():
            return "rare - library use only"
        free = len(self.available_copies())
        if free == 0:
            return "all copies on loan"
        return f"{free} available"

    def to_row(self):
        """Return the book as a dictionary for the CSV file."""
        return {
            "book_id": self.book_id,
            "title": self.title,
            "author": self.author,
            "year": self.year,
        }

    def __str__(self):
        return f"{self.title} - {self.author} ({self.year})"
