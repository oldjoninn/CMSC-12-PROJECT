"""The terminal version: the numbered menu of v1, backed by the same Library."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, time, timedelta

from .dates import format_date, format_time, parse_date, parse_time
from .library import DEFAULT_LOAN_DAYS, Library, LibraryError
from .models import Book, Loan
from .storage import Storage, StorageError, open_library


def ask(prompt: str, input_fn: Callable[[str], str] = input) -> str:
    return input_fn(prompt).strip()


def ask_date(prompt: str, default: date | None = None, input_fn=input) -> date:
    hint = f" [{format_date(default)}]" if default else " (e.g. 9 Jan 2024)"
    while True:
        text = input_fn(f"{prompt}{hint}: ").strip()
        if not text and default:
            return default
        try:
            return parse_date(text)
        except ValueError as exc:
            print(f"  {exc}")


def ask_time(prompt: str, default: time, input_fn=input) -> time:
    while True:
        text = input_fn(f"{prompt} [{format_time(default)}]: ").strip()
        if not text:
            return default
        try:
            return parse_time(text)
        except ValueError as exc:
            print(f"  {exc}")


def print_table(headers: list[str], rows: list[list[str]], empty: str) -> None:
    if not rows:
        print(f"  {empty}")
        return
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    line = "  ".join(h.ljust(w) for h, w in zip(headers, widths))
    print(f"  {line}\n  {'-' * len(line)}")
    for row in rows:
        print("  " + "  ".join(c.ljust(w) for c, w in zip(row, widths)))


class CLI:
    MENU = [
        ("Books", [("Add book", "add_book"), ("Edit book", "edit_book"), ("Delete book", "delete_book"),
                   ("Delete all books", "delete_all"), ("Search / view books", "view_books"),
                   ("View borrowed books", "borrowed_books")]),
        ("Loans", [("Borrow book", "borrow"), ("Return book", "return_book"), ("View all loans", "all_loans"),
                   ("View expected returns", "expected_returns")]),
        ("Logbook", [("Log a visit", "visit"), ("View all log entries", "all_logs"),
                     ("View transactions per day", "logs_per_day")]),
    ]

    def __init__(self, library: Library, input_fn: Callable[[str], str] = input) -> None:
        self.lib = library
        self.input = input_fn

    # ----- helpers -------------------------------------------------------
    def pick_book(self, books: list[Book], prompt: str) -> Book | None:
        if not books:
            print("  No matching books.")
            return None
        self.show_books(books)
        choice = ask(f"{prompt} (book ID, blank to cancel): ", self.input).upper()
        if not choice:
            return None
        match = next((b for b in books if b.book_id == choice), None)
        if match is None:
            print(f"  {choice} is not in the list above.")
        return match

    def show_books(self, books: list[Book]) -> None:
        print_table(["ID", "Title", "Author", "Published", "Status"],
                    [[b.book_id, b.title, b.author, format_date(b.published), self.lib.book_status(b.book_id)]
                     for b in books], "No books.")

    def show_loans(self, loans: list[Loan]) -> None:
        today = self.lib.today()
        rows = []
        for l in loans:
            status = f"Returned {format_date(l.returned_on)}" if not l.is_active else \
                f"Overdue {l.days_overdue(today)}d" if l.is_overdue(today) else "On loan"
            rows.append([l.loan_id, self.lib.book_label(l.book_id), l.borrower, format_date(l.borrowed_on),
                         format_date(l.due_on), status])
        print_table(["Loan", "Book", "Borrower", "Borrowed", "Due", "Status"], rows, "No loans.")

    def show_logs(self, entries) -> None:
        print_table(["ID", "Date", "Time", "Name", "Purpose", "Book"],
                    [[e.log_id, format_date(e.day), format_time(e.at), e.name, e.purpose.value,
                      self.lib.book_label(e.book_id) if e.book_id else "-"] for e in entries], "No entries.")

    # ----- actions -------------------------------------------------------
    def add_book(self) -> None:
        book = self.lib.add_book(ask("Title: ", self.input), ask("Author: ", self.input),
                                 ask_date("Date published", input_fn=self.input))
        print(f"  Added '{book.title}' as {book.book_id}.")

    def edit_book(self) -> None:
        book = self.pick_book(self.lib.search_books(ask("Search title/author: ", self.input)), "Edit which book")
        if book:
            title = ask(f"New title [{book.title}]: ", self.input) or book.title
            author = ask(f"New author [{book.author}]: ", self.input) or book.author
            published = ask_date("New date published", book.published, self.input)
            self.lib.edit_book(book.book_id, title, author, published)
            print("  Book updated.")

    def delete_book(self) -> None:
        book = self.pick_book(self.lib.search_books(ask("Search title/author: ", self.input)), "Delete which book")
        if book and ask(f"Delete '{book.title}'? (y/n): ", self.input).lower() == "y":
            self.lib.delete_book(book.book_id)
            print("  Deleted.")

    def delete_all(self) -> None:
        if ask(f"Delete all {len(self.lib.books)} books? (y/n): ", self.input).lower() == "y":
            print(f"  Deleted {self.lib.delete_all_books()} books.")
        else:
            print("  No books were deleted.")

    def view_books(self) -> None:
        self.show_books(self.lib.search_books(ask("Search (blank for all): ", self.input)))

    def borrowed_books(self) -> None:
        self.show_books(self.lib.borrowed_books())

    def borrow(self) -> None:
        book = self.pick_book(self.lib.search_books(ask("Search title/author: ", self.input), "Available"),
                              "Borrow which book")
        if not book:
            return
        name = ask("Borrower's name: ", self.input)
        borrowed = ask_date("Borrow date", self.lib.today(), self.input)
        at = ask_time("Time", self.lib.now_time(), self.input)
        due = ask_date("Due date", borrowed + timedelta(days=DEFAULT_LOAN_DAYS), self.input)
        loan = self.lib.borrow_book(book.book_id, name, borrowed, due, at)
        print(f"  '{book.title}' lent to {loan.borrower} as {loan.loan_id}, due {format_date(loan.due_on)}.")

    def return_book(self) -> None:
        active = self.lib.active_loans()
        self.show_loans(active)
        if not active:
            return
        loan_id = ask("Return which loan (loan ID, blank to cancel): ", self.input).upper()
        if loan_id:
            returned = ask_date("Return date", self.lib.today(), self.input)
            at = ask_time("Time", self.lib.now_time(), self.input)
            loan = self.lib.return_book(loan_id, returned, at)
            print(f"  '{self.lib.book_label(loan.book_id)}' returned by {loan.borrower}.")

    def all_loans(self) -> None:
        self.show_loans(self.lib.all_loans())

    def expected_returns(self) -> None:
        self.show_loans(self.lib.due_on(ask_date("Due on", self.lib.today(), self.input)))

    def visit(self) -> None:
        entry = self.lib.log_visit(ask("Your name: ", self.input), ask_date("Date", self.lib.today(), self.input),
                                   ask_time("Time", self.lib.now_time(), self.input))
        print(f"  Log entry created with ID {entry.log_id}.")

    def all_logs(self) -> None:
        self.show_logs(self.lib.log_entries())

    def logs_per_day(self) -> None:
        self.show_logs(self.lib.log_entries(ask_date("Date", self.lib.today(), self.input)))

    # ----- loop ----------------------------------------------------------
    def run(self) -> None:
        print("\nWelcome to the library :DD")
        if ask("Sign the visitor log? (y/n): ", self.input).lower() == "y":
            self.safely(self.visit)
        actions = [method for _group, items in self.MENU for _label, method in items]
        while True:
            print("\n=== Library Inventory System ===")
            number = 1
            for group, items in self.MENU:
                print(f"-- {group}")
                for label, _method in items:
                    print(f"{number:>3}. {label}")
                    number += 1
            print(f"{number:>3}. Exit")
            choice = ask("Enter your choice: ", self.input)
            if choice == str(number):
                print("All changes are saved. Goodbye!")
                return
            if choice.isdigit() and 1 <= int(choice) < number:
                self.safely(getattr(self, actions[int(choice) - 1]))
            else:
                print("Invalid choice. Please try again.")

    def safely(self, action: Callable[[], None]) -> None:
        try:
            action()
        except LibraryError as exc:
            print(f"  ✗ {exc}")


def run(data_dir: str | None = None) -> None:
    try:
        library, notice = open_library(Storage(data_dir))
    except StorageError as exc:
        raise SystemExit(f"Could not open the library: {exc}")
    if notice:
        print(notice)
    try:
        CLI(library).run()
    except (KeyboardInterrupt, EOFError):
        print("\nAll changes are saved. Goodbye!")
