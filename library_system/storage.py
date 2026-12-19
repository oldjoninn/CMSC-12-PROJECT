"""Saving and loading the library as an encrypted file.

The library is written as JSON, encrypted with Fernet (from the
``cryptography`` package), to ``data/library.dat``. The key sits next to it
in ``data/filekey.key`` and is created on first run. Both files are kept out
of git, because a key committed beside the data it locks protects nothing.

Writes go to a temporary file that then replaces the old one in a single
step, so a crash mid-save can never leave a half-written or unencrypted file
(v1 decrypted the save file in place on every load).

``import_legacy`` reads the comma-separated save format of v1 so existing
records carry over.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from .dates import parse_date, parse_time
from .library import Library
from .models import Book, Loan, LogEntry, Purpose

FORMAT_VERSION = 2
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"


class StorageError(Exception):
    """The save file exists but cannot be read; it is left untouched."""


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class Storage:
    def __init__(self, data_dir: Path | str | None = None) -> None:
        data_dir = data_dir or os.environ.get("LIBRARY_DATA_DIR") or DEFAULT_DATA_DIR
        self.data_dir = Path(data_dir)
        self.data_file = self.data_dir / "library.dat"
        self.key_file = self.data_dir / "filekey.key"

    # ----- key -----------------------------------------------------------
    def _fernet(self, create: bool) -> Fernet:
        if not self.key_file.exists():
            if not create:
                raise StorageError(f"The key file {self.key_file} is missing, so the library cannot be decrypted.")
            _atomic_write(self.key_file, Fernet.generate_key())
            try:
                os.chmod(self.key_file, 0o600)
            except OSError:
                pass
        return Fernet(self.key_file.read_bytes().strip())

    # ----- save / load ---------------------------------------------------
    def save(self, library: Library) -> None:
        snapshot = {
            "version": FORMAT_VERSION,
            "counters": library.counters,
            "books": [b.to_dict() for b in library.books.values()],
            "logs": [e.to_dict() for e in library.logs.values()],
            "loans": [l.to_dict() for l in library.loans.values()],
        }
        token = self._fernet(create=True).encrypt(json.dumps(snapshot, indent=1).encode("utf-8"))
        _atomic_write(self.data_file, token)

    def load_into(self, library: Library) -> bool:
        """Fill ``library`` from disk. Returns False when there is no save yet."""
        if not self.data_file.exists():
            return False
        try:
            raw = self._fernet(create=False).decrypt(self.data_file.read_bytes())
            snapshot = json.loads(raw)
            books = [Book.from_dict(d) for d in snapshot["books"]]
            logs = [LogEntry.from_dict(d) for d in snapshot["logs"]]
            loans = [Loan.from_dict(d) for d in snapshot["loans"]]
        except InvalidToken:
            raise StorageError(
                f"{self.data_file} could not be decrypted with {self.key_file}. "
                "The key may have been replaced. Nothing was overwritten."
            ) from None
        except (KeyError, ValueError, TypeError) as exc:
            raise StorageError(f"{self.data_file} is damaged ({exc}). Nothing was overwritten.") from None
        library.books = {b.book_id: b for b in books}
        library.logs = {e.log_id: e for e in logs}
        library.loans = {l.loan_id: l for l in loans}
        library.counters.update(snapshot.get("counters", {}))
        return True


# ----- v1 import ---------------------------------------------------------
def _number(identifier: str) -> int:
    digits = "".join(ch for ch in identifier if ch.isdigit())
    return int(digits) if digits else 0


def parse_legacy(text: str, library: Library) -> None:
    """Read v1's save format (one record per line, comma-separated) into ``library``."""
    books, logs, borrows = [], [], []
    for line in text.splitlines():
        parts = [p.strip() for p in line.strip().split(",")]
        if len(parts) >= 6 and parts[4] in ("Available", "Unavailable"):
            books.append(parts)
        elif len(parts) == 5 and parts[0].startswith("L") and parts[4] in ("visit", "borrow", "return"):
            logs.append(parts)
        elif len(parts) == 4 and parts[2].startswith("L"):
            borrows.append(parts)

    for book_id, title, author, published, *_ in books:
        try:
            library.books[book_id] = Book(book_id, title, author, parse_date(published))
        except ValueError:
            continue
    for log_id, name, day, at, purpose in logs:
        try:
            library.logs[log_id] = LogEntry(log_id, name, parse_date(day), parse_time(at), Purpose(purpose))
        except ValueError:
            continue

    unavailable = {b[0] for b in books if b[4] == "Unavailable"}
    for old_id, book_id, log_id, due in borrows:
        log = library.logs.get(log_id)
        if log is None or book_id not in library.books:
            continue
        try:
            due_on = parse_date(due)
        except ValueError:
            continue
        log.book_id = book_id
        loan = Loan(f"BR{_number(old_id)}", book_id, log.name, log.day, due_on, log_id)
        if book_id not in unavailable:
            # v1 did not record which return belonged to which borrow, so
            # take the borrower's first return on or after the borrow date.
            match = next(
                (e for e in sorted(library.logs.values(), key=lambda e: (e.day, e.at))
                 if e.purpose is Purpose.RETURN and e.name.lower() == log.name.lower() and e.day >= log.day),
                None,
            )
            loan.returned_on = match.day if match else max(log.day, due_on)
            if match:
                match.book_id = book_id
                loan.return_log_id = match.log_id
        library.loans[loan.loan_id] = loan

    library.counters["book"] = max([library.counters["book"], *map(_number, library.books)])
    library.counters["log"] = max([library.counters["log"], *map(_number, library.logs)])
    library.counters["loan"] = max([library.counters["loan"], *map(_number, library.loans)])


def import_legacy(save_file: Path, key_file: Path, library: Library) -> bool:
    """Import a v1 ``savefiles.dat``. Handles both encrypted and plain files."""
    if not save_file.exists():
        return False
    raw = save_file.read_bytes()
    if key_file.exists():
        try:
            raw = Fernet(key_file.read_bytes().strip()).decrypt(raw)
        except (InvalidToken, ValueError):
            pass  # v1 sometimes left the file decrypted on disk
    try:
        parse_legacy(raw.decode("utf-8"), library)
    except UnicodeDecodeError:
        raise StorageError(f"{save_file} is not a readable v1 save file.") from None
    return True


def open_library(storage: Storage, clock=None, legacy_dir: Path = PROJECT_ROOT) -> tuple[Library, str | None]:
    """Load the library, importing a v1 save on first run. Returns (library, notice)."""
    library = Library(clock=clock) if clock else Library()
    notice = None
    if not storage.load_into(library):
        if import_legacy(legacy_dir / "savefiles.dat", legacy_dir / "filekey.key", library):
            storage.save(library)
            notice = f"Imported {len(library.books)} books and {len(library.logs)} log entries from the v1 save file."
    library.on_change = storage.save
    return library, notice
