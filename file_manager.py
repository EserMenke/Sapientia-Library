"""Reading and writing the CSV data files.

Every file access goes through here, so the rest of the code does not
need to care about paths, encodings or the csv module.
"""

import csv
import os

from exceptions import DataFileError

# The data folder sits next to this file, so the program works no matter
# from which directory it is started.
DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# Shown when a file exists but cannot be read or written. On Windows this
# usually means it is open in another program, such as Excel.
FILE_IN_USE_HINT = ("Close the file if it is open in another program "
                    "(e.g. Excel) and try again.")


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
        raise DataFileError(filename, "file not found",
                            "Make sure the 'data' folder is next to main.py.")
    except OSError as error:
        raise DataFileError(filename, str(error), FILE_IN_USE_HINT)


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
        raise DataFileError(filename, str(error), FILE_IN_USE_HINT)


def append_row(filename, fieldnames, row, folder=DATA_FOLDER):
    """Add a single row to the end of an existing CSV file."""
    path = get_path(filename, folder)
    try:
        with open(path, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writerow(row)
    except OSError as error:
        raise DataFileError(filename, str(error), FILE_IN_USE_HINT)
