"""Reading and writing the CSV files, plus a few date helpers.

Every file access goes through here, so the rest of the code does not
need to care about paths, encodings or the csv module.
"""

import csv
import os
from datetime import date

from exceptions import DataFileError

# The data folder sits next to this file, so the program works no matter
# from which directory it is started.
DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# Dates are stored as ISO text (2026-12-17) in the CSV files and shown to
# the user in the European day/month/year format.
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


def get_path(filename, folder=DATA_FOLDER):
    """Return the full path of a data file."""
    return os.path.join(folder, filename)


def read_rows(filename, folder=DATA_FOLDER):
    """Read a CSV file and return its rows as dictionaries.

    Raises DataFileError if the file is missing or cannot be read.
    """
    path = get_path(filename, folder)
    try:
        with open(path, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            rows = []
            for row in reader:
                rows.append(row)
            return rows
    except FileNotFoundError:
        raise DataFileError(filename, "file not found")
    except OSError as error:
        raise DataFileError(filename, str(error))


def write_rows(filename, fieldnames, rows, folder=DATA_FOLDER):
    """Overwrite a CSV file with a header line and the given rows."""
    path = get_path(filename, folder)
    try:
        with open(path, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
    except OSError as error:
        raise DataFileError(filename, str(error))


def append_row(filename, fieldnames, row, folder=DATA_FOLDER):
    """Add a single row to the end of an existing CSV file."""
    path = get_path(filename, folder)
    try:
        with open(path, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writerow(row)
    except OSError as error:
        raise DataFileError(filename, str(error))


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
