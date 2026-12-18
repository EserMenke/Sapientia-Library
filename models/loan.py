"""Borrowing records of the library."""

from datetime import timedelta

from file_manager import date_to_text, format_date

LOAN_PERIOD_DAYS = 14
# A late return locks one borrowing right for this many days.
LOCK_PERIOD_DAYS = 14


class Loan:
    """One copy lent to one member.

    The record stays in the file after the book comes back, because it
    also remembers the lock if the book was late (lock_until).
    return_date stays None while the book is still out.
    """

    def __init__(self, loan_id, copy_id, username, loan_date, due_date,
                 return_date=None, lock_until=None):
        self.loan_id = loan_id
        self.copy_id = copy_id
        self.username = username
        self.loan_date = loan_date
        self.due_date = due_date
        self.return_date = return_date
        self.lock_until = lock_until
        self.copy = None

    def is_active(self):
        """Return True while the book has not been returned."""
        return self.return_date is None

    def is_overdue(self, today):
        """Return True if the book is still out after its due date."""
        return self.is_active() and today > self.due_date

    def days_left(self, today):
        """Return the days until the due date (negative when overdue)."""
        return (self.due_date - today).days

    def mark_returned(self, today):
        """Close the loan, and lock one right if the book came back late.

        Only the end date of the lock is saved. Comparing it with today's
        date tells whether it is still running, so nothing has to run in
        the background. Returns True if the book was late.
        """
        self.return_date = today
        if today > self.due_date:
            self.lock_until = today + timedelta(days=LOCK_PERIOD_DAYS)
            return True
        return False

    def lock_is_active(self, today):
        """Return True if this loan currently locks a borrowing right."""
        return self.lock_until is not None and today < self.lock_until

    def book_title(self):
        """Return the title of the borrowed book (or the copy id)."""
        if self.copy is not None and self.copy.book is not None:
            return self.copy.book.title
        return self.copy_id

    def status_text(self, today):
        """Return a human readable status such as '5 days left'."""
        days = self.days_left(today)
        if days > 1:
            return f"{days} days left (due {format_date(self.due_date)})"
        if days == 1:
            return f"1 day left (due {format_date(self.due_date)})"
        if days == 0:
            return "due TODAY"
        due = format_date(self.due_date)
        return f"OVERDUE by {-days} day(s) (was due {due})"

    def to_row(self):
        """Return the loan as a dictionary for the CSV file."""
        return {
            "loan_id": self.loan_id,
            "copy_id": self.copy_id,
            "username": self.username,
            "loan_date": date_to_text(self.loan_date),
            "due_date": date_to_text(self.due_date),
            "return_date": date_to_text(self.return_date),
            "lock_until": date_to_text(self.lock_until),
        }

    def __str__(self):
        return (f"{self.loan_id}: {self.book_title()} [{self.copy_id}]"
                f" - {self.username}")
