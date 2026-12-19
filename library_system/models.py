"""The three kinds of records the library keeps."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time
from enum import Enum


class Purpose(str, Enum):
    """Why someone appears in the logbook."""

    VISIT = "visit"
    BORROW = "borrow"
    RETURN = "return"


@dataclass
class Book:
    book_id: str
    title: str
    author: str
    published: date

    def to_dict(self) -> dict:
        return {
            "book_id": self.book_id,
            "title": self.title,
            "author": self.author,
            "published": self.published.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Book":
        return cls(data["book_id"], data["title"], data["author"], date.fromisoformat(data["published"]))


@dataclass
class LogEntry:
    log_id: str
    name: str
    day: date
    at: time
    purpose: Purpose
    book_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "log_id": self.log_id,
            "name": self.name,
            "day": self.day.isoformat(),
            "at": self.at.strftime("%H:%M"),
            "purpose": self.purpose.value,
            "book_id": self.book_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LogEntry":
        return cls(
            data["log_id"],
            data["name"],
            date.fromisoformat(data["day"]),
            time.fromisoformat(data["at"]),
            Purpose(data["purpose"]),
            data.get("book_id"),
        )


@dataclass
class Loan:
    """One borrowing of one book. ``returned_on`` stays None while it is out."""

    loan_id: str
    book_id: str
    borrower: str
    borrowed_on: date
    due_on: date
    borrow_log_id: str
    returned_on: date | None = None
    return_log_id: str | None = None

    @property
    def is_active(self) -> bool:
        return self.returned_on is None

    def is_overdue(self, today: date) -> bool:
        return self.is_active and today > self.due_on

    def days_overdue(self, today: date) -> int:
        return max(0, (today - self.due_on).days) if self.is_active else 0

    def to_dict(self) -> dict:
        return {
            "loan_id": self.loan_id,
            "book_id": self.book_id,
            "borrower": self.borrower,
            "borrowed_on": self.borrowed_on.isoformat(),
            "due_on": self.due_on.isoformat(),
            "borrow_log_id": self.borrow_log_id,
            "returned_on": self.returned_on.isoformat() if self.returned_on else None,
            "return_log_id": self.return_log_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Loan":
        returned = data.get("returned_on")
        return cls(
            data["loan_id"],
            data["book_id"],
            data["borrower"],
            date.fromisoformat(data["borrowed_on"]),
            date.fromisoformat(data["due_on"]),
            data["borrow_log_id"],
            date.fromisoformat(returned) if returned else None,
            data.get("return_log_id"),
        )
