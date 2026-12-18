# Sapientia Library - Design Decisions

Decisions for the B100 Individual Project, written down before starting the code so they don't get lost.

## General
- Theme: Sapientia Library (borrowing books) plus online orders from the library's partner bookstore, **Antiquus Bookstore**.
- Interface: console (terminal), numbered menus with `print()` / `input()`. No GUI.
- Data: CSV files (`csv` module). Only the Python standard library is used.

## Classes
- `Person` → `Member`, `Librarian` (inheritance)
- `Book`, `BookCopy` (a copy's `cover_type` is paperback / hardcover / limited, plus a `loanable` field)
- `Loan`, `Library`, `Bookstore`, `Order`, `StoreItem` (one cover type of a book in the bookstore: price, stock and sale status)
- Custom errors inherit from a common `LibraryError` class, which inherits from `Exception`: `BookNotAvailableError`, `BorrowLimitError`, `OverdueLoanError`, `OutOfStockError` etc. Most of them carry useful fields (book title, limit, next due date) and a hint shown to the user.
- The brief asks for at least 4 methods per class, so every main class gets at least 4.

## Folder structure
`main.py`, `models/` (person, book, loan, order, store_item), `services/` (library, bookstore), `exceptions.py`, `file_manager.py` (CSV files), `dates.py` (today and date formats), `data/` (CSV files), `tests/` (unittest), `README.md`

## Login
- Opening menu: Log in / Register / Exit. Nothing can be done without logging in.
- Log in: `username password` on one line. Register: `username password password`.
- Register only creates member accounts. Librarian accounts come ready in the CSV (in real life the library management creates them).
- No spaces in usernames or passwords, and no characters that could break the code or the CSV file (usernames: letters, digits, `_ . -`).
- Usernames don't depend on upper and lower case: "Alice" and "alice" are the same account, so the same name can't be registered twice.
- Passwords are stored with `hashlib.sha256`. The demo accounts are listed in the README and the report.
- Browse catalogue is only in the menu after logging in.

## Catalogue and copies
- The books are real books (title, author, year).
- Most books have 3 paperback + 3 hardcover copies that can be borrowed.
- Every book also has 1 reading copy: it can't be borrowed, only read inside the library. Its cover type depends on the book, mostly hardcover.
- Some books also have a limited copy. It shows as "Limited" in the catalogue and has no borrow option (library use only).
- 1-2 rare books exist only as a single limited copy, with no copies to borrow.
- The catalogue shows due dates. Only librarians see who has a copy.
- Every physical copy has a code, e.g. `B256-H1`: hardcover copy 1 of book B256 (`P` paperback, `R` reading copy, `L` limited). Librarians use it to track which copy is where; explained in the README.
- A big book list: 7-13 books per letter + "Others" (titles starting with a number, e.g. 1984). Letters like Q, X, Z can have fewer.
- Leading "The", "A", "An" are ignored when sorting and grouping by letter ("The Hobbit" → H).
- Browsing: pick a letter (A–Z / Others) or search by title or author.

## Borrowing rules
- Loan period 14 days, at most 3 books at the same time.
- A member with an overdue book can't borrow anything. Their borrowing rights show as "0 (blocked)" instead of a number, so it doesn't contradict the warning.
- The menus talk about "borrowing rights" and "locked rights".
- A member can't have two copies of the same book at once.
- Every late return locks 1 borrowing right for 14 days from the return day. Locks stack: a member who returns 3 books late can't borrow anything for 2 weeks. The end date is saved in the loan record, so nothing has to run in the background.
- No renewals and no reservations.
- All new dates come from the real date, since there is no way to know when the program will be run and fixed dates would go out of date.
- "Today" comes from a single function (`current_date()` in `dates.py`) and nowhere else. One setting there (`SIMULATED_TODAY`) can switch the whole program to a fixed day, so the dates stay consistent everywhere.
- The sample data has only 1-2 deliberately old loan records (to show overdue books). No ready-made penalty records.

### Member side
- Borrowing and returning are physical: members can't borrow or return books from the program. The book details say "To borrow this book, ask at the library desk."
- The first option in the member menu is "Browse catalogue". The "Borrowed: 1/3   Borrowing rights left: 2" line is shown under the "Find a book" title.
- A member with an overdue book or a locked right gets a warning line, and the first option shows as "Browse catalogue (!)".
- "My loans" shows the days left (or days overdue) for each book, active locks and the borrowing rights left.

### Librarian side
- **Register loan:** pick the book → see whether it's available and how many paperbacks / hardcovers are free → pick the cover type → pick the member (username) → see their rights left, locks and overdue books → confirm → the loan is saved. This is the only way to lend a book in the program.
- If one cover type has run out, the system says which type is available. Before confirming, it shows exactly what is being lent, e.g. `1984 - George Orwell, hardcover -> alice`.
- **Register return:** enter the username → the member's borrowed books are listed → pick the returned book → the loan is closed. If the book is late, the 14-day lock is saved right away.
- **View active loans:** there could be hundreds of loans, so instead of one long list there are 4 options:
  1. Sort by closest deadline: all active loans, nearest due date first.
  2. Search by member: enter a username to see their books, locks and rights.
  3. Active penalties: overdue books (out the longest first) and rights locked by late returns.
  4. Search by book title: active loans whose title contains the search text.

## Restock
- In the librarian menu, books whose loanable copies are all out get a "Restock" option. Choosing it shows an "Order sent to supplier" message.
- Restock orders are shared by all librarians and saved in `restock.csv` (book, librarian, date). Once one librarian orders a book, it shows as "(on delivery)" in the list and nobody can order it again; the message says who ordered it and when.
- An order is no longer needed once a copy of the book is back on the shelf, so it is dropped then. Arriving copies aren't simulated.
- To make the restock feature easy to try, some old books have only one loanable copy. Their reading copies stay.
- carol's sample loan is on one of these books, so the restock list isn't empty when a librarian logs in. Lending one of the others with "Register loan" adds it to the list. Explained in the README.

## Bookstore
- The bookstore is called **Antiquus Bookstore**, menu title "ANTIQUUS BOOKSTORE - Partner of Sapientia Library".
- Only members can order. The bookstore's stock is separate from the library copies, and some books can be sold out. Members with overdue books can still order.
- Currency: euro (€).
- Every book is sold as paperback and hardcover, each with its own price and stock. Paperbacks cost between €7 and €12, hardcovers between €13 and €18, in steps of €0.50 (no .99 prices). A book can be sold out in one type and still available in the other.
- Discounts: items marked `on_sale` in the CSV are a fixed 20% off. The sale is set per cover type, so some books are on sale in both types and some only as a paperback or only as a hardcover. Then a volume discount on the total number of books: 3+ books 10%, 5+ books 15%, 10+ books 20%. More than one copy of the same book can be bought.
- Flow: add to cart → view cart → continue (checkout).
- Delivery choice: "Home delivery – 2 days (work in progress)" and "Pick up at Sapientia Library – 1 day".
- After choosing pickup, payment choice: "Card payment (work in progress)" and "Payment on delivery".
- The "work in progress" options are visible in the menu; choosing one shows "This option is not available yet" and the question is asked again. This is noted in the code and in the README.
- Order status: the ready date is the order date plus the delivery time, shown as one line like "Ready for pickup on ... – payment on delivery". No "Delivered" state. Orders can't be cancelled.
- Order numbers look like `#001` ("Order #001 placed!"); after #999 they simply continue as #1000.

## Saving
- Every change is saved to the CSV files right away. If a file can't be written (e.g. it's open in Excel), the program shows an error that tells the user to close the file and try again.
- Prices are rounded to cents at every step, so the lines in the cart always add up to the total.

## Tests
- Short `unittest` tests in the `tests/` folder: discount calculation, borrowing limit, overdue block, late return lock, article sorting, login/register checks, active loan lists, order numbers, shared restock orders, sale per cover type. Run with `python -m unittest`. Used in the "Testing and Demonstration" section of the report.
