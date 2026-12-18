"""Sapientia Library - console application (run with: python main.py).

Members can browse the catalogue, check their loans and order books
from Antiquus Bookstore. Borrowing and returning happen at the library
desk, so those are done from the librarian menu.
"""

from exceptions import (
    BookNotAvailableError,
    DataFileError,
    LibraryError,
    NotFoundError,
)
from dates import current_date, format_date
from models.book import LOANABLE_TYPES, OTHERS
from models.order import (
    DELIVERY_DAYS,
    DELIVERY_LABELS,
    HOME_DELIVERY,
    LIBRARY_PICKUP,
    PAY_ON_DELIVERY,
    PAYMENT_LABELS,
    Order,
)
from models.store_item import SALE_DISCOUNT, SALE_TEXT
from services.bookstore import Bookstore
from services.library import Library

WIDTH = 64

# Home delivery and card payment are only shown in the checkout menus for
# now. Real deliveries and card payments are a bit beyond me at this
# point, and in an offline project like this one they would not make
# much sense anyway :D  Choosing one of them prints this message.
NOT_AVAILABLE = "This option is not available yet. Please choose another one."


# Small input / output helpers

def print_header(title):
    """Print a title between two lines."""
    print()
    print("=" * WIDTH)
    print(title)
    print("=" * WIDTH)


def show_error(error):
    """Print a LibraryError together with its hint."""
    print(f"\n[!] {error}")
    if error.has_hint():
        print(f"    {error.hint}")


def pause():
    """Wait until the user presses Enter."""
    input("\nPress Enter to continue...")


def ask_yes_no(question):
    """Ask a yes/no question until a valid answer is given."""
    while True:
        answer = input(f"{question} (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please answer with y or n.")


def ask_menu_choice(options):
    """Print the menu options and return the key the user picks.

    options is a list of (key, label) pairs, e.g. [("1", "Log in")].
    """
    valid_keys = []
    for key, label in options:
        print(f"  {key}. {label}")
        valid_keys.append(key)
    while True:
        choice = input("Choose an option: ").strip()
        if choice in valid_keys:
            return choice
        print("Invalid choice, please try again.")


def choose_from_list(items, describe, prompt):
    """Show a numbered list and return the picked item (None for 0).

    describe is a function that turns one item into a line of text.
    """
    if not items:
        print("Nothing to show.")
        return None
    for number, item in enumerate(items, start=1):
        print(f"  {number:>3}. {describe(item)}")
    while True:
        answer = input(f"{prompt} (number, 0 to go back): ").strip()
        if answer == "0":
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(items):
            return items[int(answer) - 1]
        print("Invalid number, please try again.")


def ask_quantity():
    """Ask for a number of copies; return None if the user cancels."""
    while True:
        answer = input("How many copies? (0 to cancel): ").strip()
        try:
            quantity = int(answer)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if quantity == 0:
            return None
        if quantity < 0:
            print("The number cannot be negative.")
            continue
        return quantity


# Finding books (shared by members, librarians and the bookstore)

def catalog_line(book):
    """Return one catalogue line: title, author, year and availability."""
    return f"{book}  [{book.availability_text()}]"


def ask_letter_group(library):
    """Show the letter overview and return the books of the chosen group."""
    groups = library.letter_groups()
    letters = sorted(groups)
    if OTHERS in letters:
        letters.remove(OTHERS)
    # Print the overview, eight groups per line: "A (10)  B (11) ...".
    line = ""
    for count, letter in enumerate(letters, start=1):
        line += f"{letter} ({groups[letter]})  "
        if count % 8 == 0:
            print("  " + line)
            line = ""
    if line:
        print("  " + line)
    if OTHERS in groups:
        print(f"  # = titles starting with a number ({groups[OTHERS]})")

    while True:
        answer = input("Enter a letter, # for numbers, or 0 to go back: ")
        answer = answer.strip().upper()
        if answer == "0":
            return None
        if answer == "#" and OTHERS in groups:
            return library.books_by_letter(OTHERS)
        if answer in groups:
            return library.books_by_letter(answer)
        print("There are no books under that letter.")


def ask_search(library):
    """Ask for a search text and return the matching books (or None)."""
    query = input("Title or author contains (empty to go back): ").strip()
    if query == "":
        return None
    books = library.search_books(query)
    if not books:
        print(f"No books match '{query}'.")
        return None
    return books


def select_book(library, describe, note=""):
    """Let the user find a book by first letter or by searching.

    describe formats one book for the list, and note is an optional line
    shown under the title. Returns the chosen book, or None.
    """
    while True:
        print_header("Find a book")
        if note:
            print(note + "\n")
        choice = ask_menu_choice([
            ("1", "Browse by first letter"),
            ("2", "Search by title or author"),
            ("0", "Back"),
        ])
        if choice == "0":
            return None
        if choice == "1":
            books = ask_letter_group(library)
        else:
            books = ask_search(library)
        if books is None:
            continue
        print()
        book = choose_from_list(books, describe, "Select a book")
        if book is not None:
            return book


def print_book_details(book, show_holders):
    """Print the copies of a book and how many are available.

    Librarians (show_holders=True) also see who has each copy.
    """
    today = current_date()
    print_header(str(book))
    for cover_type in LOANABLE_TYPES:
        copies = book.loanable_copies(cover_type)
        if not copies:
            continue
        free = len(book.available_copies(cover_type))
        line = (f"  {cover_type.capitalize():<10}: "
                f"{free} of {len(copies)} available")
        next_due = book.next_due_date(cover_type)
        if next_due is not None:
            line += f" (next copy due back {format_date(next_due)})"
        print(line)
        if show_holders:
            for copy in copies:
                if copy.is_on_loan():
                    loan = copy.current_loan
                    marker = "  << OVERDUE" if loan.is_overdue(today) else ""
                    print(f"      Copy {copy.copy_id} - {loan.username}, "
                          f"due {format_date(loan.due_date)}{marker}")
    for copy in book.library_only_copies():
        print(f"  {copy.label()} - library use only, cannot be borrowed")
    if not book.can_be_borrowed():
        print("  This is a rare book: it can only be read inside the library.")


# Loans (librarian side, plus the status shown to members)

def choose_cover_type(library, book):
    """Ask for paperback or hardcover (skipped if only one is free).

    Returns None if the user cancels, and raises BookNotAvailableError
    if no copy is free at all.
    """
    types = library.available_cover_types(book)
    if not types:
        raise BookNotAvailableError(book.title, book.next_due_date())
    if len(types) == 1:
        print(f"\nOnly {types[0]} copies are available right now.")
        return types[0]

    print("\nWhich cover type?")
    options = []
    for number, cover_type in enumerate(types, start=1):
        free = len(book.available_copies(cover_type))
        label = f"{cover_type.capitalize()} ({free} available)"
        options.append((str(number), label))
    options.append(("0", "Cancel"))
    choice = ask_menu_choice(options)
    if choice == "0":
        return None
    return types[int(choice) - 1]


def loan_description(book, cover_type):
    """Return the text that tells exactly what is being borrowed."""
    return f"{book.title} - {book.author}, {cover_type}"


def rights_summary(member):
    """Return the short "Borrowed / Borrowing rights" line of a member."""
    today = current_date()
    return (f"Borrowed: {len(member.active_loans())}/{member.MAX_LOANS}   "
            f"Borrowing rights left: {member.rights_left_text(today)}")


def print_member_status(member):
    """Print the loans, locks and borrowing rights of a member."""
    today = current_date()
    active = member.active_loans()
    print(f"Member: {member.username}")
    print(f"  Borrowed books        : {len(active)} of {member.MAX_LOANS}")
    for loan in active:
        print(f"     - {loan.book_title()} [{loan.copy_id}]: "
              f"{loan.status_text(today)}")
    locks = member.active_locks(today)
    if locks:
        print(f"  Locked rights         : {len(locks)} (late returns)")
        for loan in locks:
            print(f"     - '{loan.book_title()}' was returned late, "
                  f"right back on {format_date(loan.lock_until)}")
    overdue = member.overdue_loans(today)
    if overdue:
        print(f"  Overdue books         : {len(overdue)} - "
              "no borrowing until they are returned")
    print(f"  Borrowing rights left : {member.rights_left_text(today)}")


def ask_member(library):
    """Ask for a member username until it is valid; None if cancelled."""
    while True:
        username = input("Member username (0 to cancel): ").strip()
        if username == "0" or username == "":
            return None
        try:
            return library.get_member(username)
        except NotFoundError as error:
            show_error(error)


def register_loan(library):
    """Librarian flow: book -> cover type -> member -> check -> confirm."""
    book = select_book(library, catalog_line)
    if book is None:
        return
    print_book_details(book, show_holders=True)
    if not book.can_be_borrowed():
        print("\nThis book cannot be lent.")
        pause()
        return
    try:
        cover_type = choose_cover_type(library, book)
        if cover_type is None:
            return
        print()
        member = ask_member(library)
        if member is None:
            return
        print()
        print_member_status(member)
        library.check_loan(member, book)
        print(f"\nLoan: {loan_description(book, cover_type)} "
              f"-> {member.username}")
        if ask_yes_no("Confirm loan?"):
            loan = library.borrow_book(member, book, cover_type)
            print(f"\nLoan {loan.loan_id} registered: copy {loan.copy_id}, "
                  f"due back on {format_date(loan.due_date)}.")
    except LibraryError as error:
        show_error(error)
    pause()


def register_return(library):
    """Librarian flow: member -> their borrowed books -> returned book."""
    print_header("Register return")
    member = ask_member(library)
    if member is None:
        return
    loans = member.active_loans()
    if not loans:
        print(f"{member.username} has no borrowed books.")
        pause()
        return

    today = current_date()

    def loan_line(loan):
        return (f"{loan.book_title()} [{loan.copy_id}] - "
                f"{loan.status_text(today)}")

    print(f"\nBooks borrowed by {member.username}:")
    loan = choose_from_list(loans, loan_line, "Which book was returned?")
    if loan is None:
        return
    try:
        was_late = library.return_loan(loan)
    except LibraryError as error:
        show_error(error)
        pause()
        return
    print(f"\nReturn of '{loan.book_title()}' [{loan.copy_id}] registered.")
    if was_late:
        print(f"The book was late: one borrowing right of "
              f"{member.username} is locked until "
              f"{format_date(loan.lock_until)}.")
    pause()


def print_loans(loans, empty_message):
    """Print one line per loan, or a message if the list is empty."""
    today = current_date()
    if not loans:
        print(empty_message)
    for loan in loans:
        print(f"  {loan.book_title()} [{loan.copy_id}] - {loan.username}: "
              f"{loan.status_text(today)}")


def show_penalties(library):
    """Print the overdue books and the rights locked by late returns."""
    print_header("Active penalties")
    today = current_date()
    overdue = library.overdue_loans(today)
    locks = library.active_locks(today)

    print("Overdue books (borrowed longest ago first):")
    if not overdue:
        print("  No overdue books.")
    for loan in overdue:
        print(f"  {loan.book_title()} [{loan.copy_id}] - {loan.username}, "
              f"borrowed {format_date(loan.loan_date)}, "
              f"{loan.status_text(today)}")

    print("\nLocked borrowing rights (late returns):")
    if not locks:
        print("  No locked rights.")
    for loan in locks:
        print(f"  {loan.username} - '{loan.book_title()}' was returned "
              f"late, right back on {format_date(loan.lock_until)}")
    pause()


def active_loans_menu(library):
    """Menu for looking through the active loans.

    With hundreds of loans one long list would be useless, so the
    librarian can sort or search them instead.
    """
    while True:
        print_header("Active loans")
        loans = library.active_loans()
        overdue = library.overdue_loans()
        print(f"{len(loans)} book(s) on loan, {len(overdue)} overdue.\n")
        choice = ask_menu_choice([
            ("1", "Sort by closest deadline"),
            ("2", "Search by member"),
            ("3", "Active penalties"),
            ("4", "Search by book title"),
            ("0", "Back"),
        ])
        if choice == "0":
            return
        if choice == "1":
            print_header("Active loans - closest deadline first")
            print_loans(loans, "No books are on loan.")
            pause()
        elif choice == "2":
            member = ask_member(library)
            if member is not None:
                print()
                print_member_status(member)
                pause()
        elif choice == "3":
            show_penalties(library)
        else:
            text = input("Book title contains (empty to go back): ").strip()
            if text:
                print()
                print_loans(library.search_active_loans(text),
                            f"No book matching '{text}' is on loan.")
                pause()


def restock_menu(library, librarian):
    """List books whose loanable copies are all out and offer Restock."""
    def restock_line(book):
        return f"{book}  {librarian.restock_label(library, book)}"

    while True:
        print_header("Restock")
        books = library.books_needing_restock()
        if not books:
            print("Every borrowable book has at least one copy on the shelf.")
            pause()
            return
        print("All loanable copies of these books are on loan:")
        book = choose_from_list(books, restock_line,
                                "Select a book to restock")
        if book is None:
            return
        try:
            print(librarian.request_restock(library, book))
        except LibraryError as error:
            show_error(error)
        pause()


# Catalogue screens

def member_catalog(library, member):
    """Browse the catalogue as a member. Borrowing is done at the desk."""
    while True:
        book = select_book(library, catalog_line, rights_summary(member))
        if book is None:
            return
        print_book_details(book, show_holders=False)
        if book.can_be_borrowed():
            print("\nTo borrow this book, ask at the library desk.")
        pause()


def librarian_catalog(library, librarian):
    """Browse the catalogue as a librarian (holders and restock shown)."""
    while True:
        book = select_book(library, catalog_line)
        if book is None:
            return
        print_book_details(book, show_holders=True)
        if book.all_loanable_out():
            print()
            print("All loanable copies of this book are on loan.")
            if library.restock_request_for(book) is not None:
                print(librarian.request_restock(library, book))
            elif ask_yes_no("Restock this book?"):
                try:
                    print(librarian.request_restock(library, book))
                except LibraryError as error:
                    show_error(error)
        pause()


# Bookstore

def store_line(bookstore, book):
    """Return one line of the bookstore list: title, sale and stock."""
    items = bookstore.items_for_book(book)
    if not items:
        return f"{book.title} - {book.author}  [not sold here]"
    # A sale can be on both cover types or only on one of them. Only the
    # cover types that are still in stock count.
    sale_covers = []
    for item in items:
        if item.on_sale and item.is_in_stock():
            sale_covers.append(item.cover_type)
    if len(sale_covers) == len(items):
        sale = f"  {SALE_TEXT}"
    elif sale_covers:
        sale = f"  {SALE_TEXT} on {' and '.join(sale_covers)}"
    else:
        sale = ""
    stock_parts = []
    for item in items:
        if item.is_in_stock():
            stock_parts.append(f"{item.cover_type}: {item.stock}")
    if stock_parts:
        stock = ", ".join(stock_parts)
    else:
        stock = "sold out"
    return f"{book.title} - {book.author}{sale}  [{stock}]"


def choose_store_item(bookstore, book, cart):
    """Show the cover types of a book and let the user pick one.

    Returns the chosen StoreItem, or None if nothing is chosen.
    """
    items = bookstore.items_for_book(book)
    in_stock = []
    for item in items:
        print(f"  {item.cover_type.capitalize():<10}: {item.price_text()}"
              f"  ({item.stock} in stock, "
              f"{cart.quantity_of(item.item_id())} in your cart)")
        if item.is_in_stock():
            in_stock.append(item)
    if not in_stock:
        print("\nSorry, this book is sold out.")
        return None

    print("\nWhich cover type?")
    options = []
    for number, item in enumerate(in_stock, start=1):
        options.append((str(number), item.cover_type.capitalize()))
    options.append(("0", "Cancel"))
    choice = ask_menu_choice(options)
    if choice == "0":
        return None
    return in_stock[int(choice) - 1]


def store_browse(bookstore, cart):
    """Find a book in the bookstore and add copies to the cart."""
    def describe(book):
        return store_line(bookstore, book)

    while True:
        book = select_book(bookstore.library, describe)
        if book is None:
            return
        print_header(str(book))
        if not bookstore.items_for_book(book):
            print("Sorry, this book is not sold here.")
            pause()
            continue
        try:
            item = choose_store_item(bookstore, book, cart)
            if item is not None:
                quantity = ask_quantity()
                if quantity is not None:
                    bookstore.add_to_cart(cart, item.item_id(), quantity)
                    print(f"Added {quantity} x '{item.label()}' "
                          f"to your cart.")
        except LibraryError as error:
            show_error(error)
        pause()


def print_cart(bookstore, cart):
    """Print the cart lines and every discount."""
    for item_id, quantity in cart.items.items():
        item = bookstore.get_item(item_id)
        sale = " (sale)" if item.on_sale else ""
        line_total = item.unit_price() * quantity
        print(f"  {quantity:>2} x {item.label(38):<38} "
              f"€{item.unit_price():>6.2f}{sale:<7} = €{line_total:>7.2f}")

    totals = bookstore.calculate_totals(cart)
    count = cart.total_quantity()
    print("  " + "-" * (WIDTH - 4))
    print(f"  {'Price without discounts':<34}: €{totals['full_price']:.2f}")
    if totals["sale_savings"] > 0:
        label = f"Sale discount (-{int(SALE_DISCOUNT * 100)}%)"
        print(f"  {label:<34}: -€{totals['sale_savings']:.2f}")
    if totals["tier_rate"] > 0:
        percent = int(totals["tier_rate"] * 100)
        label = f"Volume discount ({percent}% for {count} books)"
        print(f"  {label:<34}: -€{totals['tier_savings']:.2f}")
    else:
        print(f"  Tip: {bookstore.tier_tip()}")
    print(f"  {'TOTAL':<34}: €{totals['total']:.2f}")


def ask_delivery():
    """Ask how the order should be delivered, or None if cancelled.

    Home delivery is only a placeholder for now, so choosing it just
    prints a message and asks again.
    """
    home_days = DELIVERY_DAYS[HOME_DELIVERY]
    pickup_days = DELIVERY_DAYS[LIBRARY_PICKUP]
    while True:
        print("\nHow would you like to receive your books?")
        choice = ask_menu_choice([
            ("1", f"Home delivery - {home_days} days (work in progress)"),
            ("2", f"Pick up at Sapientia Library - {pickup_days} day"),
            ("0", "Cancel"),
        ])
        if choice == "0":
            return None
        if choice == "1":
            print(NOT_AVAILABLE)
            continue
        return LIBRARY_PICKUP


def ask_payment():
    """Ask how the order will be paid, or None if cancelled.

    Card payment is a placeholder too, same as home delivery.
    """
    while True:
        print("\nHow would you like to pay?")
        choice = ask_menu_choice([
            ("1", "Card payment (work in progress)"),
            ("2", "Payment on delivery"),
            ("0", "Cancel"),
        ])
        if choice == "0":
            return None
        if choice == "1":
            print(NOT_AVAILABLE)
            continue
        return PAY_ON_DELIVERY


def checkout(bookstore, cart):
    """Ask delivery and payment, then place the order if confirmed.

    Returns True if the order went through.
    """
    print_header("Checkout")
    delivery = ask_delivery()
    if delivery is None:
        return False
    payment = ask_payment()
    if payment is None:
        return False

    print_header("Order summary")
    print_cart(bookstore, cart)
    days = DELIVERY_DAYS[delivery]
    day_word = "day" if days == 1 else "days"
    print(f"\n  Delivery: {DELIVERY_LABELS[delivery]} ({days} {day_word})")
    print(f"  Payment : {PAYMENT_LABELS[payment]}")
    if not ask_yes_no("\nPlace the order?"):
        return False
    try:
        order = bookstore.place_order(cart, delivery, payment)
    except LibraryError as error:
        show_error(error)
        pause()
        return False
    print(f"\nOrder {order.order_id} placed! Total: €{order.total:.2f}")
    print(order.status_text(current_date()))
    pause()
    return True


def cart_menu(bookstore, cart):
    """Show the cart: check out, remove a book or empty it.

    Returns the cart to keep using (a new empty one after an order).
    """
    def cart_line(item_id):
        label = bookstore.get_item(item_id).label()
        return f"{cart.quantity_of(item_id)} x {label}"

    while True:
        print_header("Your cart")
        if cart.is_empty():
            print("Your cart is empty.")
            pause()
            return cart
        print_cart(bookstore, cart)
        print()
        choice = ask_menu_choice([
            ("1", "Continue to checkout"),
            ("2", "Remove a book"),
            ("3", "Empty the cart"),
            ("0", "Back"),
        ])
        if choice == "0":
            return cart
        if choice == "1":
            if checkout(bookstore, cart):
                return Order(cart.username)
        elif choice == "2":
            item_id = choose_from_list(list(cart.items), cart_line,
                                       "Remove which book?")
            if item_id is not None:
                cart.remove_item(item_id)
        elif choice == "3":
            if ask_yes_no("Remove every book from the cart?"):
                cart = Order(cart.username)


def show_my_orders(bookstore, member):
    """Print the orders of the member with their status."""
    print_header("My orders")
    today = current_date()
    orders = bookstore.orders_for(member.username)
    if not orders:
        print("You have not ordered anything yet.")
    for order in orders:
        print(f"  {order.order_id}  {format_date(order.order_date)}  "
              f"{order.total_quantity()} book(s)  €{order.total:.2f}")
        for item_id, quantity in order.items.items():
            item = bookstore.items.get(item_id)
            label = item.label() if item is not None else item_id
            print(f"       {quantity} x {label}")
        print(f"       Status: {order.status_text(today)}")
    pause()


def bookstore_menu(bookstore, member, cart):
    """Bookstore main menu. Returns the cart so it survives leaving."""
    while True:
        print_header("ANTIQUUS BOOKSTORE - Partner of Sapientia Library")
        choice = ask_menu_choice([
            ("1", "Browse books for sale"),
            ("2", f"View cart ({cart.total_quantity()} book(s))"),
            ("3", "My orders"),
            ("0", "Back to the library"),
        ])
        if choice == "0":
            return cart
        if choice == "1":
            store_browse(bookstore, cart)
        elif choice == "2":
            cart = cart_menu(bookstore, cart)
        else:
            show_my_orders(bookstore, member)


# Main menus

def member_menu(library, bookstore, member):
    """Menu shown to a logged-in member."""
    # The cart lives as long as the member is logged in.
    cart = Order(member.username)
    while True:
        today = current_date()
        print_header(f"MEMBER MENU - {member.username}")
        catalogue_label = "Browse catalogue"
        if member.overdue_loans(today):
            print("!! You have overdue books. "
                  "Please return them to the library.\n")
            catalogue_label += " (!)"
        elif member.active_locks(today):
            print("!! Some of your borrowing rights are locked "
                  "because of late returns.\n")
            catalogue_label += " (!)"
        choice = ask_menu_choice([
            ("1", catalogue_label),
            ("2", "My loans"),
            ("3", "Bookstore"),
            ("0", "Log out"),
        ])
        if choice == "0":
            print("Logged out.")
            return
        if choice == "1":
            member_catalog(library, member)
        elif choice == "2":
            print_header("My loans")
            print_member_status(member)
            print("\nBooks are borrowed and returned at the library desk.")
            pause()
        else:
            cart = bookstore_menu(bookstore, member, cart)


def librarian_menu(library, librarian):
    """Menu shown to a logged-in librarian."""
    while True:
        restock_count = len(library.books_needing_restock())
        print_header(f"LIBRARIAN MENU - {librarian.username}")
        choice = ask_menu_choice([
            ("1", "Browse catalogue"),
            ("2", "Register loan"),
            ("3", "Register return"),
            ("4", "View active loans"),
            ("5", f"Restock ({restock_count} book(s) with no free copy)"),
            ("0", "Log out"),
        ])
        if choice == "0":
            print("Logged out.")
            return
        if choice == "1":
            librarian_catalog(library, librarian)
        elif choice == "2":
            register_loan(library)
        elif choice == "3":
            register_return(library)
        elif choice == "4":
            active_loans_menu(library)
        else:
            restock_menu(library, librarian)


def login_screen(library):
    """Read "username password" from one line and log the user in."""
    print("\nEnter your username and password separated by a space.")
    parts = input("> ").split()
    if len(parts) != 2:
        print("Please type exactly two words: username password")
        return None
    try:
        user = library.login(parts[0], parts[1])
    except LibraryError as error:
        show_error(error)
        return None
    print(f"\n{user.welcome_message()}")
    return user


def register_screen(library):
    """Read "username password password" from one line and register."""
    print("\nChoose a username and type your password twice, "
          "separated by spaces.")
    print("Example: jane secret1 secret1")
    parts = input("> ").split()
    if len(parts) != 3:
        print("Please type exactly three words: username password password")
        return None
    try:
        member = library.register_member(parts[0], parts[1], parts[2])
    except LibraryError as error:
        show_error(error)
        return None
    print(f"\nAccount created. {member.welcome_message()}")
    return member


def start_menu(library):
    """Opening menu. Returns the logged-in user, or None to exit."""
    while True:
        print_header("SAPIENTIA LIBRARY")
        choice = ask_menu_choice([
            ("1", "Log in"),
            ("2", "Register"),
            ("0", "Exit"),
        ])
        if choice == "0":
            return None
        if choice == "1":
            user = login_screen(library)
        else:
            user = register_screen(library)
        if user is not None:
            return user


def main():
    """Load the data and run the menus until the user exits."""
    library = Library()
    bookstore = Bookstore(library)
    try:
        library.load()
        bookstore.load()
    except DataFileError as error:
        show_error(error)
        print("The program cannot start without its data files.")
        return

    while True:
        user = start_menu(library)
        if user is None:
            print("Goodbye!")
            return
        if user.is_librarian():
            librarian_menu(library, user)
        else:
            member_menu(library, bookstore, user)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C or a closed input stream ends the program politely.
        print("\nGoodbye!")
