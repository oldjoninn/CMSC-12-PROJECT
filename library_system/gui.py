"""The desktop app: a sidebar with Dashboard, Books, Loans and Logbook pages."""

from __future__ import annotations

import tkinter as tk
from datetime import timedelta
from tkinter import messagebox, ttk

from . import __version__
from .dates import format_date, format_time, parse_date, parse_time
from .library import DEFAULT_LOAN_DAYS, Library, LibraryError
from .models import Purpose
from .storage import Storage, StorageError, open_library
from .theme import PALETTE as P
from .theme import Fonts, apply_theme
from .widgets import Field, FormDialog, PillGroup, Row, SearchEntry, Table, Toast, card, confirm

STATUS_TAGS = {"Available": "success", "On loan": "warning", "Overdue": "danger", "Returned": "muted"}


def book_choice(library: Library, book_id: str) -> str:
    book = library.books[book_id]
    return f"{book.book_id} · {book.title} — {book.author}"


class Page(ttk.Frame):
    title = ""
    subtitle = ""

    def __init__(self, app: "App") -> None:
        super().__init__(app.content, padding=(32, 28, 32, 24))
        self.app = app
        self.library = app.library
        header = ttk.Frame(self)
        header.pack(fill="x")
        text = ttk.Frame(header)
        text.pack(side="left", fill="x", expand=True)
        self.title_label = ttk.Label(text, text=self.title, style="Title.TLabel")
        self.title_label.pack(anchor="w")
        self.subtitle_label = ttk.Label(text, text=self.subtitle, style="Subtitle.TLabel")
        self.subtitle_label.pack(anchor="w", pady=(2, 0))
        self.actions = ttk.Frame(header)
        self.actions.pack(side="right", anchor="s")
        self.build()

    def build(self) -> None: ...

    def refresh(self) -> None: ...

    def action(self, text: str, command, style: str = "TButton") -> ttk.Button:
        button = ttk.Button(self.actions, text=text, command=command, style=style)
        button.pack(side="right", padx=(8, 0))
        return button


# ----------------------------------------------------------------------------
class DashboardPage(Page):
    title = "Good day!"
    subtitle = ""

    def build(self) -> None:
        self.action("Log a visit", self.app.log_visit_dialog)
        self.action("Lend a book", self.app.lend_dialog)
        self.action("Add a book", self.app.add_book_dialog, "Accent.TButton")

        self.stats = ttk.Frame(self)
        self.stats.pack(fill="x", pady=(24, 20))
        self.stat_values: dict[str, tk.Label] = {}
        for index, (key, label, color) in enumerate((
            ("total_books", "Books in catalog", P["ink"]),
            ("available", "Available", P["success"]),
            ("on_loan", "On loan", P["warning"]),
            ("overdue", "Overdue", P["danger"]),
            ("visits_today", "Visits today", P["sidebar"]),
        )):
            outer, inner = card(self.stats, padding=16)
            outer.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 12, 0))
            self.stats.grid_columnconfigure(index, weight=1, uniform="stat")
            tk.Frame(inner, bg=color, height=3, width=28).pack(anchor="w", pady=(0, 10))
            value = tk.Label(inner, text="0", bg=P["surface"], fg=color, font=self.app.fonts.stat)
            value.pack(anchor="w")
            tk.Label(inner, text=label, bg=P["surface"], fg=P["muted"], font=self.app.fonts.small).pack(anchor="w")
            self.stat_values[key] = value

        panels = ttk.Frame(self)
        panels.pack(fill="both", expand=True)
        panels.grid_columnconfigure(0, weight=3, uniform="panel")
        panels.grid_columnconfigure(1, weight=2, uniform="panel")
        panels.grid_rowconfigure(0, weight=1)

        outer, inner = card(panels)
        outer.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        head = tk.Frame(inner, bg=P["surface"])
        head.pack(fill="x", pady=(0, 10))
        ttk.Label(head, text="Books out right now", style="Heading.TLabel").pack(side="left")
        ttk.Button(head, text="All loans →", command=lambda: self.app.show("loans")).pack(side="right")
        self.loans = Table(inner, [
            ("book", "Book", 180, "w"), ("borrower", "Borrower", 95, "w"),
            ("due", "Due", 100, "w"), ("status", "Status", 100, "w"),
        ], "No books are out.\nLend one from the Books page.", height=8)
        self.loans.pack(fill="both", expand=True)
        self.loans.on_activate(lambda: self.app.show("loans"))

        outer, inner = card(panels)
        outer.grid(row=0, column=1, sticky="nsew")
        head = tk.Frame(inner, bg=P["surface"])
        head.pack(fill="x", pady=(0, 10))
        ttk.Label(head, text="Recent activity", style="Heading.TLabel").pack(side="left")
        ttk.Button(head, text="Logbook →", command=lambda: self.app.show("logbook")).pack(side="right")
        self.activity = Table(inner, [
            ("who", "Who", 95, "w"), ("what", "What", 70, "w"), ("when", "When", 130, "w"),
        ], "Nothing logged yet.", height=8)
        self.activity.pack(fill="both", expand=True)

    def _when(self, day, at) -> str:
        delta = (self.library.today() - day).days
        label = "Today" if delta == 0 else "Yesterday" if delta == 1 else day.strftime("%d %b").lstrip("0")
        return f"{label}, {format_time(at).lstrip('0')}"

    def refresh(self) -> None:
        lib = self.library
        today = lib.today()
        hour = lib.now().hour
        greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
        self.title_label.configure(text=f"{greeting}!")
        self.subtitle_label.configure(text=f"{today.strftime('%A')}, {format_date(today)} · here is how the library stands.")
        stats = lib.stats()
        for key, label in self.stat_values.items():
            label.configure(text=str(getattr(stats, key)))

        rows = []
        for loan in lib.active_loans():
            status = "Overdue" if loan.is_overdue(today) else "On loan"
            days = (loan.due_on - today).days
            note = f"{loan.days_overdue(today)}d overdue" if status == "Overdue" else \
                "Due today" if days == 0 else f"{days}d left"
            rows.append(Row(loan.loan_id, (lib.book_label(loan.book_id), loan.borrower, format_date(loan.due_on), note),
                            (lib.book_label(loan.book_id), loan.borrower, loan.due_on, days), (STATUS_TAGS[status],)))
        self.loans.set_rows(rows)

        self.activity.set_rows([
            Row(e.log_id, (e.name, e.purpose.value.title(), self._when(e.day, e.at)),
                tags=("muted",) if e.purpose is Purpose.VISIT else ())
            for e in lib.log_entries()[:12]
        ])


# ----------------------------------------------------------------------------
class BooksPage(Page):
    title = "Books"
    subtitle = "Every title in the catalog. Double-click a row to edit it."

    def build(self) -> None:
        self.action("Add a book", self.app.add_book_dialog, "Accent.TButton")
        self.action("Delete all", self.delete_all, "Danger.TButton")

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(22, 12))
        self.query = tk.StringVar()
        self.query.trace_add("write", lambda *_: self.refresh())
        self.search_entry = SearchEntry(bar, "Search title, author or ID…", self.query, width=30)
        self.search_entry.pack(side="left")
        self.filter = PillGroup(bar, ("All", "Available", "On loan", "Overdue"), lambda _v: self.refresh())
        self.filter.pack(side="left", padx=(14, 0))
        self.delete_btn = ttk.Button(bar, text="Delete", command=self.delete_selected, style="Danger.TButton", width=7)
        self.delete_btn.pack(side="right")
        self.edit_btn = ttk.Button(bar, text="Edit", command=self.edit_selected, width=6)
        self.edit_btn.pack(side="right", padx=(0, 8))
        self.lend_btn = ttk.Button(bar, text="Lend", command=self.lend_selected, width=6)
        self.lend_btn.pack(side="right", padx=(0, 8))

        outer, inner = card(self, padding=4)
        outer.pack(fill="both", expand=True)
        self.table = Table(inner, [
            ("id", "ID", 70, "w"), ("title", "Title", 280, "w"), ("author", "Author", 200, "w"),
            ("published", "Published", 120, "w"), ("status", "Status", 120, "w"),
        ], "No books match.\nAdd one with “Add a book”.")
        self.table.pack(fill="both", expand=True)
        self.table.on_select(self.update_buttons)
        self.table.on_activate(self.edit_selected)
        self.table.tree.bind("<Delete>", lambda _e: self.delete_selected())

    def refresh(self) -> None:
        lib = self.library
        books = lib.search_books(self.query.get(), self.filter.get())
        rows = []
        for b in books:
            status = lib.book_status(b.book_id)
            rows.append(Row(b.book_id, (b.book_id, b.title, b.author, format_date(b.published), status),
                            (int(b.book_id[1:]), b.title, b.author, b.published, status), (STATUS_TAGS[status],)))
        self.table.set_rows(rows)
        total = len(lib.books)
        self.subtitle_label.configure(text=f"{len(books)} of {total} book{'s' if total != 1 else ''} shown. Double-click a row to edit it.")
        self.update_buttons()

    def update_buttons(self) -> None:
        book_id = self.table.selected()
        has = book_id is not None and book_id in self.library.books
        for button in (self.edit_btn, self.delete_btn):
            button.state(["!disabled"] if has else ["disabled"])
        self.lend_btn.state(["!disabled"] if has and self.library.is_available(book_id) else ["disabled"])

    def edit_selected(self) -> None:
        if (book_id := self.table.selected()) in self.library.books:
            self.app.edit_book_dialog(book_id)

    def lend_selected(self) -> None:
        if (book_id := self.table.selected()) in self.library.books:
            self.app.lend_dialog(book_id)

    def delete_selected(self) -> None:
        book_id = self.table.selected()
        if book_id not in self.library.books:
            return
        book = self.library.books[book_id]
        confirm(self, "Delete this book?", f"“{book.title}” by {book.author} will be removed from the catalog. "
                "Its past loans stay in the records.", "Delete book",
                lambda: self.app.run(lambda: self.library.delete_book(book_id), f"Deleted “{book.title}”."))

    def delete_all(self) -> None:
        count = len(self.library.books)
        if not count:
            self.app.toast.show("The catalog is already empty.", "info")
            return
        confirm(self, "Delete every book?", f"All {count} books will be removed from the catalog. This cannot be undone.",
                f"Delete {count} books", lambda: self.app.run(self.library.delete_all_books, "The catalog is now empty."))


# ----------------------------------------------------------------------------
class LoansPage(Page):
    title = "Loans"
    subtitle = "Who has what, and when it is due back."

    def build(self) -> None:
        self.return_btn = self.action("Mark returned", self.return_selected)
        self.action("Lend a book", self.app.lend_dialog, "Accent.TButton")

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(22, 12))
        self.filter = PillGroup(bar, ("Active", "Overdue", "Returned", "All"), lambda _v: self.refresh())
        self.filter.pack(side="left")
        ttk.Button(bar, text="Clear", command=self.clear_due).pack(side="right")
        self.due = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.due, width=16)
        entry.pack(side="right", padx=(8, 8))
        entry.bind("<Return>", lambda _e: self.refresh())
        entry.bind("<FocusOut>", lambda _e: self.refresh())
        self.due_entry = entry
        ttk.Label(bar, text="Due on", style="Muted.TLabel").pack(side="right")

        outer, inner = card(self, padding=4)
        outer.pack(fill="both", expand=True)
        self.table = Table(inner, [
            ("id", "Loan", 70, "w"), ("book", "Book", 240, "w"), ("borrower", "Borrower", 160, "w"),
            ("borrowed", "Borrowed", 110, "w"), ("due", "Due", 110, "w"), ("status", "Status", 150, "w"),
        ], "No loans here.")
        self.table.pack(fill="both", expand=True)
        self.table.on_select(self.update_buttons)
        self.table.on_activate(self.return_selected)

    def clear_due(self) -> None:
        self.due.set("")
        self.refresh()

    def refresh(self) -> None:
        lib = self.library
        today = lib.today()
        due_text = self.due.get().strip()
        due_day = None
        self.due_entry.configure(style="TEntry")
        if due_text:
            try:
                due_day = parse_date(due_text)
            except ValueError:
                self.due_entry.configure(style="Invalid.TEntry")

        choice = self.filter.get()
        loans = {"Active": lib.active_loans, "Overdue": lib.overdue_loans, "All": lib.all_loans,
                 "Returned": lambda: [l for l in lib.all_loans() if not l.is_active]}[choice]()
        if due_day:
            loans = [l for l in loans if l.due_on == due_day]

        rows = []
        for loan in loans:
            if not loan.is_active:
                status, label = "Returned", f"Returned {format_date(loan.returned_on)}"
            elif loan.is_overdue(today):
                status, label = "Overdue", f"Overdue by {loan.days_overdue(today)}d"
            else:
                status, label = "On loan", "On loan"
            rows.append(Row(loan.loan_id, (loan.loan_id, lib.book_label(loan.book_id), loan.borrower,
                                           format_date(loan.borrowed_on), format_date(loan.due_on), label),
                            (int(loan.loan_id[2:]), lib.book_label(loan.book_id), loan.borrower,
                             loan.borrowed_on, loan.due_on, label), (STATUS_TAGS[status],)))
        self.table.set_rows(rows)
        where = f" due on {format_date(due_day)}" if due_day else ""
        self.subtitle_label.configure(text=f"{len(rows)} {choice.lower()} loan{'s' if len(rows) != 1 else ''}{where}. "
                                           "Double-click an active loan to mark it returned.")
        self.update_buttons()

    def update_buttons(self) -> None:
        loan = self.library.loans.get(self.table.selected() or "")
        self.return_btn.state(["!disabled"] if loan and loan.is_active else ["disabled"])

    def return_selected(self) -> None:
        loan = self.library.loans.get(self.table.selected() or "")
        if loan and loan.is_active:
            self.app.return_dialog(loan.loan_id)


# ----------------------------------------------------------------------------
class LogbookPage(Page):
    title = "Logbook"
    subtitle = "Every visit, borrow and return."

    def build(self) -> None:
        self.action("Log a visit", self.app.log_visit_dialog, "Accent.TButton")

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(22, 12))
        self.filter = PillGroup(bar, ("All", "Visit", "Borrow", "Return"), lambda _v: self.refresh())
        self.filter.pack(side="left")
        ttk.Button(bar, text="Clear", command=lambda: (self.day.set(""), self.refresh())).pack(side="right")
        ttk.Button(bar, text="Today", command=lambda: (self.day.set(format_date(self.library.today())),
                                                       self.refresh())).pack(side="right", padx=(0, 8))
        self.day = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.day, width=16)
        entry.pack(side="right", padx=8)
        entry.bind("<Return>", lambda _e: self.refresh())
        entry.bind("<FocusOut>", lambda _e: self.refresh())
        self.day_entry = entry
        ttk.Label(bar, text="On date", style="Muted.TLabel").pack(side="right")

        outer, inner = card(self, padding=4)
        outer.pack(fill="both", expand=True)
        self.table = Table(inner, [
            ("id", "Entry", 70, "w"), ("date", "Date", 120, "w"), ("time", "Time", 100, "w"),
            ("name", "Name", 180, "w"), ("purpose", "Purpose", 100, "w"), ("book", "Book", 240, "w"),
        ], "No entries for this view.")
        self.table.pack(fill="both", expand=True)

    def refresh(self) -> None:
        lib = self.library
        day = None
        self.day_entry.configure(style="TEntry")
        if self.day.get().strip():
            try:
                day = parse_date(self.day.get())
            except ValueError:
                self.day_entry.configure(style="Invalid.TEntry")
        choice = self.filter.get()
        purpose = None if choice == "All" else Purpose(choice.lower())
        entries = lib.log_entries(day, purpose)
        tags = {Purpose.VISIT: (), Purpose.BORROW: ("warning",), Purpose.RETURN: ("success",)}
        self.table.set_rows([
            Row(e.log_id, (e.log_id, format_date(e.day), format_time(e.at), e.name, e.purpose.value.title(),
                           lib.book_label(e.book_id) if e.book_id else "—"),
                (int(e.log_id[1:]), e.day, e.at, e.name, e.purpose.value, lib.book_label(e.book_id) if e.book_id else ""),
                tags[e.purpose])
            for e in entries
        ])
        when = f" on {format_date(day)}" if day else ""
        self.subtitle_label.configure(text=f"{len(entries)} entr{'ies' if len(entries) != 1 else 'y'}{when}.")


# ----------------------------------------------------------------------------
class App(tk.Tk):
    PAGES = (("dashboard", "Dashboard", DashboardPage), ("books", "Books", BooksPage),
             ("loans", "Loans", LoansPage), ("logbook", "Logbook", LogbookPage))

    def __init__(self, library: Library, storage: Storage, notice: str | None = None,
                 ask_visit: bool = True) -> None:
        super().__init__()
        self.library = library
        self.storage = storage
        self.title("Library Inventory System")
        self.geometry("1220x760")
        self.minsize(1040, 640)
        self.fonts: Fonts = apply_theme(self)
        self.toast = Toast(self)

        library.on_change = self._autosave
        self._build_sidebar()
        self.content = ttk.Frame(self)
        self.content.pack(side="left", fill="both", expand=True)
        self.pages: dict[str, Page] = {key: cls(self) for key, _label, cls in self.PAGES}
        self.current: str | None = None
        self.show("dashboard")
        self._bind_keys()
        self.protocol("WM_DELETE_WINDOW", self.quit_app)
        if notice:
            self.after(400, lambda: self.toast.show(notice, "info"))
        if ask_visit:
            self.after(250, self.welcome_dialog)

    # ----- layout --------------------------------------------------------
    def _build_sidebar(self) -> None:
        bar = tk.Frame(self, bg=P["sidebar"], width=232)
        bar.pack(side="left", fill="y")
        bar.pack_propagate(False)

        brand = tk.Frame(bar, bg=P["sidebar"])
        brand.pack(fill="x", padx=22, pady=(26, 30))
        logo = tk.Canvas(brand, width=34, height=30, bg=P["sidebar"], highlightthickness=0)
        for x, h, color in ((2, 24, P["accent"]), (10, 28, "#E8C9A0"), (18, 22, "#7FA99B"), (26, 26, "#D9E4DF")):
            logo.create_rectangle(x, 30 - h, x + 6, 30, fill=color, outline="")
        logo.pack(side="left")
        names = tk.Frame(brand, bg=P["sidebar"])
        names.pack(side="left", padx=(10, 0))
        tk.Label(names, text="The Library", bg=P["sidebar"], fg="#FFFFFF", font=self.fonts.brand).pack(anchor="w")
        tk.Label(names, text="Inventory System", bg=P["sidebar"], fg=P["sidebar_text"], font=self.fonts.small).pack(anchor="w")

        tk.Label(bar, text="MENU", bg=P["sidebar"], fg="#86A59B", font=self.fonts.small_bold).pack(anchor="w", padx=24, pady=(0, 6))
        self.nav: dict[str, tk.Label] = {}
        for index, (key, label, _cls) in enumerate(self.PAGES, start=1):
            item = tk.Label(bar, text=f"   {label}", anchor="w", bg=P["sidebar"], fg=P["sidebar_text"],
                            font=self.fonts.nav, padx=14, pady=10, cursor="hand2")
            item.pack(fill="x", padx=12, pady=1)
            item.bind("<Button-1>", lambda _e, k=key: self.show(k))
            item.bind("<Enter>", lambda _e, k=key: self._hover(k, True))
            item.bind("<Leave>", lambda _e, k=key: self._hover(k, False))
            self.nav[key] = item

        footer = tk.Frame(bar, bg=P["sidebar"])
        footer.pack(side="bottom", fill="x", padx=24, pady=22)
        self.save_label = tk.Label(footer, text="● All changes saved", bg=P["sidebar"], fg="#86C7A3", font=self.fonts.small)
        self.save_label.pack(anchor="w")
        tk.Label(footer, text=f"Encrypted · v{__version__}", bg=P["sidebar"], fg="#86A59B", font=self.fonts.small).pack(anchor="w", pady=(2, 0))
        tk.Label(footer, text="Ctrl+N  add a book\nCtrl+L  lend a book\nCtrl+F  search\nCtrl+1–4  switch page",
                 bg=P["sidebar"], fg="#6F9085", font=self.fonts.small, justify="left").pack(anchor="w", pady=(10, 0))

    def _hover(self, key: str, inside: bool) -> None:
        if key != self.current:
            self.nav[key].configure(bg=P["sidebar_hover"] if inside else P["sidebar"])

    def _bind_keys(self) -> None:
        self.bind_all("<Control-n>", lambda _e: self.add_book_dialog())
        self.bind_all("<Control-l>", lambda _e: self.lend_dialog())
        self.bind_all("<Control-f>", lambda _e: (self.show("books"), self.pages["books"].search_entry.focus_set()))
        for index, (key, _label, _cls) in enumerate(self.PAGES, start=1):
            self.bind_all(f"<Control-Key-{index}>", lambda _e, k=key: self.show(k))

    def show(self, key: str) -> None:
        if self.current:
            self.pages[self.current].pack_forget()
            self.nav[self.current].configure(bg=P["sidebar"], fg=P["sidebar_text"])
        self.current = key
        self.nav[key].configure(bg=P["sidebar_active"], fg="#FFFFFF")
        page = self.pages[key]
        page.refresh()
        page.pack(fill="both", expand=True)

    def refresh(self) -> None:
        if self.current:
            self.pages[self.current].refresh()

    # ----- saving --------------------------------------------------------
    def _autosave(self, library: Library) -> None:
        try:
            self.storage.save(library)
        except (OSError, StorageError) as exc:
            self.save_label.configure(text="● Not saved", fg="#F0A391")
            messagebox.showerror("Could not save", f"Your last change could not be saved:\n\n{exc}", parent=self)
            return
        self.save_label.configure(text="● All changes saved", fg="#86C7A3")

    def run(self, operation, success: str) -> None:
        """Run a library operation from a button, showing errors instead of crashing."""
        try:
            operation()
        except LibraryError as exc:
            self.toast.show(str(exc), "error")
            return
        self.refresh()
        self.toast.show(success)

    def quit_app(self) -> None:
        self._autosave(self.library)
        self.destroy()

    # ----- dialogs -------------------------------------------------------
    def _today_text(self, offset_days: int = 0) -> str:
        return format_date(self.library.today() + timedelta(days=offset_days))

    def _now_text(self) -> str:
        return format_time(self.library.now_time())

    def add_book_dialog(self) -> None:
        def submit(v: dict[str, str]) -> None:
            book = self.library.add_book(v["title"], v["author"], parse_date(v["published"]))
            self.refresh()
            self.toast.show(f"Added “{book.title}” as {book.book_id}.")
        FormDialog(self, "Add a book", "It goes into the catalog as available.", [
            Field("title", "Title"), Field("author", "Author"),
            Field("published", "Date published", hint="e.g. 9 Jan 2024"),
        ], "Add book", submit)

    def edit_book_dialog(self, book_id: str) -> None:
        book = self.library.books[book_id]

        def submit(v: dict[str, str]) -> None:
            self.library.edit_book(book_id, v["title"], v["author"], parse_date(v["published"]))
            self.refresh()
            self.toast.show(f"Saved changes to {book_id}.")
        FormDialog(self, f"Edit {book_id}", f"Currently: {self.library.book_status(book_id).lower()}.", [
            Field("title", "Title", book.title), Field("author", "Author", book.author),
            Field("published", "Date published", format_date(book.published), hint="e.g. 9 Jan 2024"),
        ], "Save changes", submit)

    def lend_dialog(self, book_id: str | None = None) -> None:
        available = [b.book_id for b in self.library.search_books(status="Available")]
        if not available:
            self.toast.show("Every book is out right now, or the catalog is empty.", "info")
            return
        choices = [book_choice(self.library, b) for b in available]
        default = book_choice(self.library, book_id) if book_id in available else choices[0]

        def submit(v: dict[str, str]) -> None:
            chosen = available[choices.index(v["book"])]
            loan = self.library.borrow_book(chosen, v["borrower"], parse_date(v["borrowed"]), parse_date(v["due"]),
                                            parse_time(v["time"]))
            self.refresh()
            self.toast.show(f"Lent “{self.library.book_label(chosen)}” to {loan.borrower}, due {format_date(loan.due_on)}.")
        FormDialog(self, "Lend a book", f"Loans default to {DEFAULT_LOAN_DAYS} days. The borrow is written to the logbook.", [
            Field("book", "Book", default, choices=choices), Field("borrower", "Borrower's name"),
            Field("borrowed", "Borrow date", self._today_text()), Field("time", "Time", self._now_text()),
            Field("due", "Due back", self._today_text(DEFAULT_LOAN_DAYS)),
        ], "Lend book", submit)

    def return_dialog(self, loan_id: str) -> None:
        loan = self.library.loans[loan_id]

        def submit(v: dict[str, str]) -> None:
            self.library.return_book(loan_id, parse_date(v["returned"]), parse_time(v["time"]))
            self.refresh()
            self.toast.show(f"“{self.library.book_label(loan.book_id)}” is back on the shelf.")
        late = loan.days_overdue(self.library.today())
        note = f" It is {late} day{'s' if late != 1 else ''} overdue." if late else ""
        FormDialog(self, "Mark as returned", f"{loan.borrower} is returning “{self.library.book_label(loan.book_id)}”.{note}", [
            Field("returned", "Return date", self._today_text()), Field("time", "Time", self._now_text()),
        ], "Mark returned", submit)

    def log_visit_dialog(self, title: str = "Log a visit", subtitle: str = "Adds the visitor to today's logbook.",
                         submit_text: str = "Log visit") -> FormDialog:
        def submit(v: dict[str, str]) -> None:
            entry = self.library.log_visit(v["name"], parse_date(v["date"]), parse_time(v["time"]))
            self.refresh()
            self.toast.show(f"Welcome, {entry.name}! Logged as {entry.log_id}.")
        return FormDialog(self, title, subtitle, [
            Field("name", "Name"), Field("date", "Date", self._today_text()), Field("time", "Time", self._now_text()),
        ], submit_text, submit)

    def welcome_dialog(self) -> None:
        self.log_visit_dialog("Welcome to the library", "Sign the visitor log, or press Esc to skip.", "Sign in")


def run(data_dir: str | None = None, ask_visit: bool = True) -> None:
    storage = Storage(data_dir)
    try:
        library, notice = open_library(storage)
    except StorageError as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Could not open the library", str(exc))
        root.destroy()
        raise SystemExit(1)
    App(library, storage, notice, ask_visit).mainloop()
