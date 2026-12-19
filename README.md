# Library Inventory System

Final project for CMSC 12 by **Ralph Benedict V. Crisostomo**.

A desktop app for running a small library. It keeps the book catalog, lends books and takes them back, and keeps a logbook of every visit, borrow and return. Everything is saved automatically to an encrypted file.

![Dashboard](docs/screenshots/dashboard.png)

> The original terminal-only version (v1) is kept on the [`v1` branch](../../tree/v1).

## Features

**Books**
- Add, edit and delete books; delete the whole catalog after a confirmation
- Search by title, author or ID as you type
- Filter by status: available, on loan or overdue
- Sort any column by clicking its heading

**Loans**
- Lend a book to a borrower; the due date defaults to 14 days later
- Mark a loan returned; the book goes back on the shelf
- See active, overdue and returned loans, or the books due back on a given day
- Overdue loans are flagged in red with how many days late they are

**Logbook**
- Sign visitors in (the app asks on start-up, as v1 did; press Esc to skip)
- Borrows and returns are logged on their own
- Filter by purpose, or see every transaction on a given day

**Dashboard**
- Counts of books, available, on loan, overdue and today's visitors
- The books that are out now, soonest due first, and the latest activity

**Saving**
- Every change is saved right away; there is no "save and exit" step to forget
- The save file is encrypted with Fernet (AES-128 with an HMAC check) from the `cryptography` package
- Saves are atomic: a crash mid-save cannot corrupt the file
- A v1 `savefiles.dat` is imported on first run

| Books | Loans | Logbook |
|---|---|---|
| ![Books](docs/screenshots/books.png) | ![Loans](docs/screenshots/loans.png) | ![Logbook](docs/screenshots/logbook.png) |

## Getting started

You need Python 3.10 or newer, with tkinter. Tkinter comes with Python on Windows and macOS. On Debian or Ubuntu, install it with `sudo apt install python3-tk`.

```bash
pip install -r requirements.txt
```

```bash
python main.py
```

Prefer the terminal? The numbered menu from v1 is still there, running on the same data:

```bash
python main.py --cli
```

| Option | What it does |
|---|---|
| `--cli` | Use the terminal menu instead of the window |
| `--data-dir PATH` | Keep the save file and key somewhere other than `./data` |
| `--no-welcome` | Skip the visitor sign-in prompt at start-up |

### Keyboard shortcuts

| Keys | Action |
|---|---|
| `Ctrl+N` | Add a book |
| `Ctrl+L` | Lend a book |
| `Ctrl+F` | Search books |
| `Ctrl+1` to `Ctrl+4` | Dashboard, Books, Loans, Logbook |
| `Enter` / double-click | Edit the selected book, or return the selected loan |
| `Delete` | Delete the selected book |
| `Esc` | Close a dialog |

### Dates and times

Dates are typed like `9 Jan 2024`. `9 January 2024`, `2024-01-09` and `Jan 9, 2024` work too. Times are typed like `08:30 AM`, `8:30am` or `17:45`. Impossible dates such as `31 Feb 2024` are rejected, and forms fill in today's date and the current time for you.

## Moving over from v1

Copy your v1 `savefiles.dat` and `filekey.key` into the project folder and start the app. Your books, log entries and loans are imported into the new format in `data/`, and the app says how many records it brought over. The old files are left as they were.

## Project layout

```
main.py                    start-up: the window, or the terminal menu with --cli
library_system/
    models.py              Book, LogEntry and Loan records
    library.py             every library rule (lending, returning, validation)
    dates.py               reading and showing dates and times
    storage.py             encrypted, atomic saving, plus the v1 importer
    gui.py                 the four pages and their dialogs
    widgets.py             tables, form dialogs, filter pills and toasts
    theme.py               colours, fonts and ttk styles
    cli.py                 the terminal menu
tests/                     unit tests for every module, plus GUI and CLI checks
```

The rules live in `library.py`, apart from any screen, so the window and the terminal menu behave the same and the rules can be tested without either.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

The GUI test needs a display. It is skipped without one; on a headless Linux machine, run the tests under `xvfb-run`.

## What changed from v1

v2 fixes these bugs in v1:

- **Book IDs could collide.** The delete counter was never updated, so after a delete a new book could take an existing book's ID and overwrite it. IDs now come from counters that only go up.
- **Loading could destroy the save file.** v1 wrote the decrypted file back to disk while loading, and hid every load error. If the program stopped at the wrong moment, the next start found a plain file, failed to decrypt it, and began with an empty library. Loading now never writes, and errors are reported.
- **Commas broke the save file.** A comma in a title, or a second borrower, split a record across fields, and the record was then dropped on load. The data is now stored as JSON.
- **Edit only looked at the first book**, because of a misplaced `break`.
- **Return could crash.** The return code could use a borrow ID that had never been set. A loan is now returned by its own ID, and the borrow record is closed.
- **"View book" printed `None`**, and "expected returns" showed the borrower list as the status.
- **Impossible dates were accepted**, such as `31 Feb 2024`.
- **Books on loan could be deleted**, which left loans pointing at nothing.
- **The key was committed next to the data it encrypts**, so the encryption protected nothing. The key is now created on each machine and kept out of git.

The three copies of the date and time checks were merged into `dates.py`, and the menu logic was split from the rules so that both can be tested.
