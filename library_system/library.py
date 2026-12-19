"""All library rules live here, apart from any screen.

The GUI and the CLI both call this class, so a rule (for example "a book
that is out cannot be deleted") is written once and tested once.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .models import Book, Loan, LogEntry, Purpose

DEFAULT_LOAN_DAYS = 14


class LibraryError(ValueError):
    """A request the library refuses, with a message fit to show the user."""


@dataclass
class Stats:
    total_books: int
    available: int
    on_loan: int
    overdue: int
    visits_today: int
    log_entries: int


def _clean(text: str, field: str) -> str:
    value = " ".join(text.split())
    if not value:
        raise LibraryError(f"{field} cannot be empty.")
    return value


class Library:
    def __init__(
        self,
        clock: Callable[[], datetime] = datetime.now,
        on_change: Callable[["Library"], None] | None = None,
    ) -> None:
        self.books: dict[str, Book] = {}
        self.logs: dict[str, LogEntry] = {}
        self.loans: dict[str, Loan] = {}
        self.counters = {"book": 0, "log": 0, "loan": 0}
        self._clock = clock
        self.on_change = on_change

    # ----- helpers -------------------------------------------------------
    def now(self) -> datetime:
        return self._clock()

    def today(self) -> date:
        return self._clock().date()

    def now_time(self) -> time:
        return self._clock().time().replace(second=0, microsecond=0)

    def _next_id(self, kind: str, prefix: str) -> str:
        # Counters only go up, so an ID is never reused after a delete
        # (v1 reused IDs and could overwrite an existing book).
        self.counters[kind] += 1
        return f"{prefix}{self.counters[kind]}"

    def _changed(self) -> None:
        if self.on_change:
            self.on_change(self)

    def get_book(self, book_id: str) -> Book:
        try:
            return self.books[book_id]
        except KeyError:
            raise LibraryError(f"No book with ID {book_id}.") from None

    def book_label(self, book_id: str) -> str:
        book = self.books.get(book_id)
        return book.title if book else f"(deleted book {book_id})"

    def active_loan_for(self, book_id: str) -> Loan | None:
        return next((l for l in self.loans.values() if l.book_id == book_id and l.is_active), None)

    def is_available(self, book_id: str) -> bool:
        return self.active_loan_for(book_id) is None

    def book_status(self, book_id: str) -> str:
        loan = self.active_loan_for(book_id)
        if loan is None:
            return "Available"
        return "Overdue" if loan.is_overdue(self.today()) else "On loan"

    # ----- books ---------------------------------------------------------
    def add_book(self, title: str, author: str, published: date) -> Book:
        if published > self.today():
            raise LibraryError("The publication date cannot be in the future.")
        book = Book(self._next_id("book", "B"), _clean(title, "Title"), _clean(author, "Author"), published)
        self.books[book.book_id] = book
        self._changed()
        return book

    def edit_book(self, book_id: str, title: str, author: str, published: date) -> Book:
        book = self.get_book(book_id)
        if published > self.today():
            raise LibraryError("The publication date cannot be in the future.")
        book.title = _clean(title, "Title")
        book.author = _clean(author, "Author")
        book.published = published
        self._changed()
        return book

    def delete_book(self, book_id: str) -> Book:
        book = self.get_book(book_id)
        if not self.is_available(book_id):
            raise LibraryError(f"'{book.title}' is on loan. Return it before deleting it.")
        del self.books[book_id]
        self._changed()
        return book

    def delete_all_books(self) -> int:
        out = [self.books[l.book_id].title for l in self.active_loans() if l.book_id in self.books]
        if out:
            raise LibraryError(f"{len(out)} book(s) are still on loan. Return them before deleting everything.")
        count = len(self.books)
        self.books.clear()
        self._changed()
        return count

    def search_books(self, query: str = "", status: str = "All") -> list[Book]:
        needle = query.strip().lower()
        found = []
        for book in self.books.values():
            if needle and needle not in book.title.lower() and needle not in book.author.lower() \
                    and needle != book.book_id.lower():
                continue
            if status != "All" and self.book_status(book.book_id) != status:
                continue
            found.append(book)
        return sorted(found, key=lambda b: (b.title.lower(), b.author.lower()))

    def borrowed_books(self) -> list[Book]:
        """v1's 'View Pending Books': every book that is currently out."""
        return [self.books[l.book_id] for l in self.active_loans() if l.book_id in self.books]

    # ----- logbook -------------------------------------------------------
    def _log(self, name: str, day: date, at: time, purpose: Purpose, book_id: str | None = None) -> LogEntry:
        entry = LogEntry(self._next_id("log", "L"), _clean(name, "Name"), day, at, purpose, book_id)
        self.logs[entry.log_id] = entry
        return entry

    def log_visit(self, name: str, day: date | None = None, at: time | None = None) -> LogEntry:
        day = day or self.today()
        if day > self.today():
            raise LibraryError("A visit cannot be logged for a future date.")
        entry = self._log(name, day, at or self.now_time(), Purpose.VISIT)
        self._changed()
        return entry

    def log_entries(self, day: date | None = None, purpose: Purpose | None = None) -> list[LogEntry]:
        entries = [
            e for e in self.logs.values()
            if (day is None or e.day == day) and (purpose is None or e.purpose == purpose)
        ]
        return sorted(entries, key=lambda e: (e.day, e.at, int(e.log_id[1:])), reverse=True)

    # ----- loans ---------------------------------------------------------
    def borrow_book(
        self,
        book_id: str,
        borrower: str,
        borrowed_on: date | None = None,
        due_on: date | None = None,
        at: time | None = None,
    ) -> Loan:
        book = self.get_book(book_id)
        if not self.is_available(book_id):
            raise LibraryError(f"'{book.title}' is already on loan.")
        borrowed_on = borrowed_on or self.today()
        due_on = due_on or borrowed_on + timedelta(days=DEFAULT_LOAN_DAYS)
        if borrowed_on > self.today():
            raise LibraryError("The borrow date cannot be in the future.")
        if due_on < borrowed_on:
            raise LibraryError("The due date cannot be before the borrow date.")
        entry = self._log(borrower, borrowed_on, at or self.now_time(), Purpose.BORROW, book_id)
        loan = Loan(self._next_id("loan", "BR"), book_id, entry.name, borrowed_on, due_on, entry.log_id)
        self.loans[loan.loan_id] = loan
        self._changed()
        return loan

    def return_book(self, loan_id: str, returned_on: date | None = None, at: time | None = None) -> Loan:
        loan = self.loans.get(loan_id)
        if loan is None:
            raise LibraryError(f"No loan with ID {loan_id}.")
        if not loan.is_active:
            raise LibraryError(f"Loan {loan_id} was already returned on {loan.returned_on}.")
        returned_on = returned_on or self.today()
        if returned_on < loan.borrowed_on:
            raise LibraryError("The return date cannot be before the borrow date.")
        if returned_on > self.today():
            raise LibraryError("The return date cannot be in the future.")
        entry = self._log(loan.borrower, returned_on, at or self.now_time(), Purpose.RETURN, loan.book_id)
        loan.returned_on = returned_on
        loan.return_log_id = entry.log_id
        self._changed()
        return loan

    def active_loans(self) -> list[Loan]:
        return sorted((l for l in self.loans.values() if l.is_active), key=lambda l: l.due_on)

    def overdue_loans(self) -> list[Loan]:
        today = self.today()
        return [l for l in self.active_loans() if l.is_overdue(today)]

    def all_loans(self) -> list[Loan]:
        return sorted(self.loans.values(), key=lambda l: (l.borrowed_on, int(l.loan_id[2:])), reverse=True)

    def due_on(self, day: date) -> list[Loan]:
        """v1's 'View Expected Returns': books still out that are due on a day."""
        return [l for l in self.active_loans() if l.due_on == day]

    # ----- summary -------------------------------------------------------
    def stats(self) -> Stats:
        on_loan = sum(1 for l in self.active_loans() if l.book_id in self.books)
        return Stats(
            total_books=len(self.books),
            available=len(self.books) - on_loan,
            on_loan=on_loan,
            overdue=len(self.overdue_loans()),
            visits_today=len(self.log_entries(self.today(), Purpose.VISIT)),
            log_entries=len(self.logs),
        )
