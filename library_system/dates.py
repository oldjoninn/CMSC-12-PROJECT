"""Parsing and formatting of the dates and times the user types.

Dates are shown as ``9 Jan 2024`` (the format used since v1) and times as
``08:30 AM``. Parsing is forgiving: it accepts full month names, any letter
case, ISO dates (``2024-01-09``) and times with or without a space before
AM/PM. Unlike v1, impossible dates such as ``31 Feb 2024`` are rejected.
"""

from __future__ import annotations

from datetime import date, datetime, time

DATE_FORMAT = "%d %b %Y"
TIME_FORMAT = "%I:%M %p"

_DATE_INPUT_FORMATS = ("%d %b %Y", "%d %B %Y", "%Y-%m-%d", "%b %d %Y", "%B %d %Y")
_TIME_INPUT_FORMATS = ("%I:%M %p", "%I:%M%p", "%H:%M")


def parse_date(text: str) -> date:
    """Turn user text into a date, or raise ValueError with a readable message."""
    cleaned = " ".join(text.replace(",", " ").split())
    if not cleaned:
        raise ValueError("Please enter a date, e.g. 9 Jan 2024.")
    for fmt in _DATE_INPUT_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"'{text.strip()}' is not a valid date. Use a format like 9 Jan 2024.")


def parse_time(text: str) -> time:
    """Turn user text into a time, or raise ValueError with a readable message."""
    cleaned = " ".join(text.upper().split())
    if not cleaned:
        raise ValueError("Please enter a time, e.g. 08:30 AM.")
    for fmt in _TIME_INPUT_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).time().replace(second=0, microsecond=0)
        except ValueError:
            continue
    raise ValueError(f"'{text.strip()}' is not a valid time. Use a format like 08:30 AM.")


def format_date(value: date | None) -> str:
    """Show a date the way the user types it: 9 Jan 2024."""
    if value is None:
        return "—"
    return f"{value.day} {value.strftime('%b %Y')}"


def format_time(value: time | None) -> str:
    if value is None:
        return "—"
    return value.strftime(TIME_FORMAT)
