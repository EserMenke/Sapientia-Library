"""Date helpers: the program's "today", and turning dates into text.

Dates are stored as ISO text (2026-12-17) in the CSV files and shown to
the user in the European day/month/year format.
"""

from datetime import date

DISPLAY_FORMAT = "%d/%m/%Y"

# The whole program asks current_date() for "today". Leave this as None to
# use the real date, or set a date such as date(2026, 11, 20) to run the
# program as if it were that day.
SIMULATED_TODAY = None


def current_date():
    """Return the date the program treats as today."""
    if SIMULATED_TODAY is None:
        return date.today()
    return SIMULATED_TODAY


def parse_date(text):
    """Convert stored ISO text to a date; an empty field becomes None."""
    if text is None or text.strip() == "":
        return None
    return date.fromisoformat(text.strip())


def date_to_text(value):
    """Convert a date to ISO text for storing; None becomes an empty field."""
    if value is None:
        return ""
    return value.isoformat()


def format_date(value):
    """Return a date in the day/month/year format shown to users."""
    return value.strftime(DISPLAY_FORMAT)
