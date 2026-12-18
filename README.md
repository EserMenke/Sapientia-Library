# Sapientia Library

A console application for **Sapientia Library**. Members can look through the
catalogue, check their loans and borrowing rights, and order books from
**Antiquus Bookstore**, the library's partner. Books are borrowed and returned
at the library desk, so librarians register every loan and return, look
through the active loans and keep an eye on stock.

Built as the Individual Project for *B100 Introduction to Computer Programming
with Python* (Gisma University of Applied Sciences).

## Installation and execution

Requirements: **Python 3.8 or newer**. Only the standard library is used, so
there is nothing to install.

```bash
cd Sapientia-Library
python main.py
```

Run the automatic tests:

```bash
python -m unittest -v
```

## Demo accounts

| Role      | Username    | Password      | Notes                                   |
|-----------|-------------|---------------|-----------------------------------------|
| Librarian | `librarian` | `library123`  |                                         |
| Librarian | `helen`     | `helen123`    |                                         |
| Member    | `alice`     | `alice123`    | no loans                                |
| Member    | `bob`       | `bob123`      | has an **overdue** copy of *1984*       |
| Member    | `carol`     | `carol123`    | has an **overdue** copy of *Leviathan*  |
| Member    | `david`     | `david123`    |                                         |
| Member    | `emma`      | `emma123`     |                                         |

New member accounts can be created with *Register*. Librarian accounts cannot
be registered from the program; like in a real library they are created by the
administration (directly in `data/users.csv`).

## Key features

**Accounts**
- Log in with `username password` on one line, register with
  `username password password`.
- Passwords are stored only as SHA-256 hashes.
- Usernames are not case-sensitive: `Alice` logs in to the `alice` account.

**Catalogue** (266 real books)
- Browse by first letter (A–Z, `#` for titles starting with a number) or search
  by title/author. Leading articles are ignored: *The Hobbit* is under **H**.
- Most books have 3 paperback + 3 hardcover copies to lend, plus one reading
  copy that stays in the library. Some books also have a *limited edition*
  (library use only); two rare books exist only as a limited edition.
- Members see how many copies are free and when the next copy is due back;
  librarians also see who holds each copy.
- Every physical copy has a code such as `B256-H1`: book `B256`, **H**ardcover
  copy 1 (`P` = paperback, `R` = reading copy, `L` = limited edition). The
  librarian uses it to know exactly which copy is out.

**Borrowing rules**
- Loan period 14 days, at most 3 books at the same time, one copy per title.
- A member with an overdue book cannot borrow anything.
- Every late return locks one borrowing right for 14 days from the return day
  (three late returns = no borrowing for two weeks).
- Books are borrowed and returned at the desk, so members cannot borrow from
  the program. They see their borrowing rights at the top of *Browse
  catalogue*, and *My loans* shows the days left for each book.
- A member with an overdue book or a locked right gets a warning, and the
  menu shows *Browse catalogue (!)*. Their rights show as `0 (blocked)`
  while a book is overdue.

**Librarian tools**
- *Register loan*: book → free paperbacks/hardcovers → cover type → member →
  member's borrowing rights, locks and overdue books → confirm.
- *Register return*: member → their borrowed books → returned book (a late
  return creates the lock automatically).
- *View active loans*, with four ways to look through them so the list stays
  usable even with hundreds of loans: sort by closest deadline, search by
  member, active penalties (overdue books, borrowed longest ago first, and
  rights locked by late returns), search by book title.
- *Restock*: books whose loanable copies are all on loan get a Restock option
  that sends a (simulated) order to the supplier. Orders are shared by all
  librarians and saved, so an ordered book shows as *(on delivery)* and cannot
  be ordered again by anyone. The order ends when a copy is returned.

  To see it quickly: a few old books have only one loanable copy
  (*Eugene Onegin*, *Leviathan*, *The Pilgrim's Progress*, *The Red and the
  Black*). *Leviathan* is already on loan to `carol`, so the librarian menu
  shows "Restock (1 book(s) with no free copy)" right after logging in. Lending
  one of the other three with *Register loan* adds it to the list.

**Antiquus Bookstore** (members only, separate stock from the library)
- Every book is sold as paperback (€7–12) and hardcover (€13–18), each with its
  own price and stock.
- Add to cart → view cart → checkout.
- Books on sale are 20% off. A sale can be on both cover types or only on the
  paperback or the hardcover. On top of that, a volume discount on the total
  number of books: 3+ books 10%, 5+ books 15%, 10+ books 20%.
- Orders get a number such as `#001` and are ready for pickup one day after
  ordering.

### Work in progress

The following options are visible in the checkout menus but **not implemented
yet**. Real deliveries and card payments are beyond the scope of an offline
console project. Choosing them shows "This option is not available yet":

- **Home delivery** (2 days) – only *Pick up at Sapientia Library* (1 day) works.
- **Card payment** – only *Payment on delivery* works.

## Example usage

A librarian lends *1984* to `alice` at the desk:

```
================================================================
SAPIENTIA LIBRARY
================================================================
  1. Log in
  2. Register
  0. Exit
Choose an option: 1

Enter your username and password separated by a space.
> librarian library123

Logged in as librarian librarian.
...
Choose an option: 2            (Register loan)
Choose an option: 2            (Search by title or author)
Title or author contains (empty to go back): orwell
    1. 1984 - George Orwell (1949)  [5 available]
    2. Animal Farm - George Orwell (1945)  [6 available]
Select a book (number, 0 to go back): 1
================================================================
1984 - George Orwell (1949)
================================================================
  Paperback : 3 of 3 available
  Hardcover : 2 of 3 available (next copy due back 16/11/2026)
      Copy B256-H1 - bob, due 16/11/2026  << OVERDUE
  Reading copy (hardcover) - library use only, cannot be borrowed

Which cover type?
  1. Paperback (3 available)
  2. Hardcover (2 available)
  0. Cancel
Choose an option: 2

Member username (0 to cancel): alice

Member: alice
  Borrowed books        : 0 of 3
  Borrowing rights left : 3

Loan: 1984 - George Orwell, hardcover -> alice
Confirm loan? (y/n): y

Loan L0003 registered: copy B256-H2, due back on 01/01/2027.
```

Trying the same for `bob` shows the error handling:

```
Member: bob
  Borrowed books        : 1 of 3
     - 1984 [B256-H1]: OVERDUE by 32 day(s) (was due 16/11/2026)
  Overdue books         : 1 - no borrowing until they are returned
  Borrowing rights left : 0 (blocked)

[!] bob has 1 overdue book(s): 1984
    Overdue books must be returned to the library first.
```

(The due dates and the number of overdue days depend on the day the program
is run.)

## Dates

All new dates (loan date, due date, return date, order date) come from one
function, `current_date()` in `dates.py`. By default it returns the real
date: nobody knows when the program will be opened, so fixed dates would make
the data go stale. Only the two demo loans of `bob` and `carol` have fixed
dates in the past, on purpose, to demonstrate overdue books.

To run the whole program on a fixed day, change one line in `dates.py`:

```python
SIMULATED_TODAY = date(2026, 11, 20)
```

Every screen, loan and order then uses that day. Set it back to `None` to use
the real date again.

## Files

```
Sapientia-Library/
├── main.py              Menus and user interaction (entry point)
├── exceptions.py        LibraryError and its subclasses
├── file_manager.py      CSV reading and writing
├── dates.py             Today's date and date formats
├── models/
│   ├── person.py        Person, Member, Librarian
│   ├── book.py          Book, BookCopy
│   ├── loan.py          Loan
│   ├── order.py         Order (also used as the shopping cart)
│   └── store_item.py    StoreItem (cover type, price, stock, sale status)
├── services/
│   ├── library.py       Library: accounts, catalogue, loans, returns
│   └── bookstore.py     Bookstore: stock, discounts, orders
├── data/
│   ├── users.csv        Accounts (username, password hash, role)
│   ├── books.csv        Book titles, authors and years
│   ├── copies.csv       Every physical copy and whether it can be lent
│   ├── loans.csv        Loan records, including return dates and locks
│   ├── store_stock.csv  Bookstore prices and stock per cover type, sale flags
│   ├── orders.csv       Placed bookstore orders
│   └── restock.csv      Restock orders sent by librarians
├── tests/
│   └── test_rules.py    unittest tests for the main rules
└── docs/
    └── design-decisions.md  Decisions made before writing the code
```

The program saves changes immediately (new account, loan, return, order,
restock), so nothing is lost when it is closed. If a file cannot be written,
for example because it is open in Excel, the program shows an error and asks
you to close the file and try again.
