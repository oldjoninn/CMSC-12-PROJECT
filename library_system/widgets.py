"""Reusable GUI pieces: cards, tables, form dialogs and toasts."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from tkinter import ttk
from typing import Any

from .theme import PALETTE as P


def card(parent: tk.Misc, padding: int = 18) -> tuple[tk.Frame, tk.Frame]:
    """A white panel with a thin border. Returns (outer, inner) frames."""
    outer = tk.Frame(parent, bg=P["surface"], highlightthickness=1, highlightbackground=P["line"], bd=0)
    inner = tk.Frame(outer, bg=P["surface"])
    inner.pack(fill="both", expand=True, padx=padding, pady=padding)
    return outer, inner


@dataclass
class Row:
    iid: str
    values: Sequence[str]
    sort_keys: Sequence[Any] | None = None
    tags: tuple[str, ...] = field(default_factory=tuple)


class Table(tk.Frame):
    """A striped, sortable Treeview with a friendly empty state."""

    def __init__(self, parent: tk.Misc, columns: Sequence[tuple[str, str, int, str]], empty_text: str,
                 height: int = 12) -> None:
        super().__init__(parent, bg=P["surface"])
        self.columns = [c[0] for c in columns]
        self.tree = ttk.Treeview(self, columns=self.columns, show="headings", selectmode="browse", height=height)
        widest = max(columns, key=lambda c: c[2])[0]
        for key, heading, width, anchor in columns:
            self.tree.heading(key, text=heading.upper(), anchor=anchor, command=lambda k=key: self._sort_by(k))
            # Only the widest column grows with the window, so short ones never clip.
            self.tree.column(key, width=width, minwidth=50, anchor=anchor, stretch=key == widest)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.tree.tag_configure("odd", background=P["surface"])
        self.tree.tag_configure("even", background=P["row_alt"])
        self.tree.tag_configure("success", foreground=P["success"])
        self.tree.tag_configure("warning", foreground=P["warning"])
        self.tree.tag_configure("danger", foreground=P["danger"])
        self.tree.tag_configure("muted", foreground=P["muted"])

        self.empty = tk.Label(self, text=empty_text, bg=P["surface"], fg=P["muted"], justify="center")
        self._rows: list[Row] = []
        self._sort: tuple[str, bool] | None = None

    def set_rows(self, rows: Sequence[Row]) -> None:
        selected = self.selected()
        self._rows = list(rows)
        if self._sort:
            self._apply_sort()
        self._render()
        if selected and self.tree.exists(selected):
            self.tree.selection_set(selected)
            self.tree.see(selected)

    def _render(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(self._rows):
            stripe = "even" if index % 2 else "odd"
            self.tree.insert("", "end", iid=row.iid, values=list(row.values), tags=(stripe, *row.tags))
        if self._rows:
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.55, anchor="center")

    def _sort_by(self, key: str) -> None:
        descending = bool(self._sort and self._sort[0] == key and not self._sort[1])
        self._sort = (key, descending)
        for col in self.columns:
            text = self.tree.heading(col, "text").rstrip(" ▲▼")
            arrow = (" ▼" if descending else " ▲") if col == key else ""
            self.tree.heading(col, text=text + arrow)
        self._apply_sort()
        self._render()

    def _apply_sort(self) -> None:
        key, descending = self._sort
        index = self.columns.index(key)

        def sort_key(row: Row) -> Any:
            value = row.sort_keys[index] if row.sort_keys else row.values[index]
            return (value is None, value.lower() if isinstance(value, str) else value)

        self._rows.sort(key=sort_key, reverse=descending)

    def selected(self) -> str | None:
        selection = self.tree.selection()
        return selection[0] if selection else None

    def on_select(self, callback: Callable[[], None]) -> None:
        self.tree.bind("<<TreeviewSelect>>", lambda _e: callback(), add="+")

    def on_activate(self, callback: Callable[[], None]) -> None:
        self.tree.bind("<Double-1>", lambda e: callback() if self.tree.identify_row(e.y) else None, add="+")
        self.tree.bind("<Return>", lambda _e: callback(), add="+")


class SearchEntry(ttk.Entry):
    """An entry that shows grey placeholder text while empty."""

    def __init__(self, parent: tk.Misc, placeholder: str, variable: tk.StringVar, **kwargs: Any) -> None:
        self._shown = tk.StringVar(value=placeholder)
        super().__init__(parent, textvariable=self._shown, foreground=P["muted"], **kwargs)
        self.placeholder = placeholder
        self.variable = variable
        self._placeholder_on = True
        self.bind("<FocusIn>", self._focus_in, add="+")
        self.bind("<FocusOut>", self._focus_out, add="+")
        self._shown.trace_add("write", self._sync)

    def _sync(self, *_args: Any) -> None:
        if not self._placeholder_on:
            self.variable.set(self._shown.get())

    def _focus_in(self, _event: tk.Event) -> None:
        if self._placeholder_on:
            self._placeholder_on = False
            self._shown.set("")
            self.configure(foreground=P["ink"])

    def _focus_out(self, _event: tk.Event) -> None:
        if not self._shown.get():
            self._placeholder_on = True
            self._shown.set(self.placeholder)
            self.configure(foreground=P["muted"])


class PillGroup(tk.Frame):
    """A row of mutually exclusive filter pills."""

    def __init__(self, parent: tk.Misc, options: Sequence[str], command: Callable[[str], None],
                 initial: str | None = None, bg: str = P["bg"]) -> None:
        super().__init__(parent, bg=bg)
        self.var = tk.StringVar(value=initial or options[0])
        for option in options:
            ttk.Radiobutton(self, text=option, value=option, variable=self.var, style="Pill.TRadiobutton",
                            command=lambda: command(self.var.get()), takefocus=False).pack(side="left", padx=(0, 4))

    def get(self) -> str:
        return self.var.get()


@dataclass
class Field:
    key: str
    label: str
    default: str = ""
    choices: Sequence[str] | None = None   # shows a read-only dropdown
    hint: str = ""


class FormDialog(tk.Toplevel):
    """A modal form. ``on_submit`` gets {key: text}; raise ValueError to show an error."""

    def __init__(self, parent: tk.Misc, title: str, subtitle: str, fields: Sequence[Field],
                 submit_text: str, on_submit: Callable[[dict[str, str]], None], danger: bool = False) -> None:
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.configure(bg=P["surface"])
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self._on_submit = on_submit
        self.vars: dict[str, tk.StringVar] = {}
        self.inputs: dict[str, ttk.Widget] = {}

        body = tk.Frame(self, bg=P["surface"])
        body.pack(fill="both", expand=True, padx=28, pady=24)
        ttk.Label(body, text=title, style="Heading.TLabel").pack(anchor="w")
        if subtitle:
            ttk.Label(body, text=subtitle, style="CardMuted.TLabel", wraplength=380, justify="left").pack(anchor="w", pady=(2, 10))

        for spec in fields:
            ttk.Label(body, text=spec.label.upper(), style="Field.TLabel").pack(anchor="w", pady=(10, 4))
            var = tk.StringVar(value=spec.default)
            if spec.choices is not None:
                widget = ttk.Combobox(body, textvariable=var, values=list(spec.choices), state="readonly", width=44)
            else:
                widget = ttk.Entry(body, textvariable=var, width=46)
            widget.pack(fill="x")
            if spec.hint:
                ttk.Label(body, text=spec.hint, style="CardMuted.TLabel").pack(anchor="w", pady=(3, 0))
            self.vars[spec.key] = var
            self.inputs[spec.key] = widget

        self.error = ttk.Label(body, text="", style="Error.TLabel", wraplength=380, justify="left")
        self.error.pack(anchor="w", pady=(12, 0))

        buttons = tk.Frame(body, bg=P["surface"])
        buttons.pack(fill="x", pady=(14, 0))
        ttk.Button(buttons, text=submit_text, style="Danger.TButton" if danger else "Accent.TButton",
                   command=self._submit).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right", padx=(0, 8))

        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())
        self._center(parent)
        self.deiconify()
        self.grab_set()
        first = next(iter(self.inputs.values()), None)
        if first is not None:
            first.focus_set()
            if isinstance(first, ttk.Entry):
                first.select_range(0, "end")

    def _center(self, parent: tk.Misc) -> None:
        self.update_idletasks()
        top = parent.winfo_toplevel()
        x = top.winfo_rootx() + (top.winfo_width() - self.winfo_reqwidth()) // 2
        y = top.winfo_rooty() + (top.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def _submit(self) -> None:
        values = {k: v.get() for k, v in self.vars.items()}
        try:
            self._on_submit(values)
        except ValueError as exc:  # LibraryError is a ValueError too
            self.error.configure(text=str(exc))
            return
        self.destroy()


def confirm(parent: tk.Misc, title: str, message: str, action: str, on_yes: Callable[[], None]) -> FormDialog:
    """A styled yes/no dialog for destructive actions."""
    def submit(_values: dict[str, str]) -> None:
        on_yes()
    return FormDialog(parent, title, message, [], action, submit, danger=True)


class Toast:
    """A small message that slides into the bottom-right corner and disappears."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.frame: tk.Frame | None = None
        self.job: str | None = None

    def show(self, message: str, kind: str = "success") -> None:
        if self.frame is not None:
            self.frame.destroy()
        if self.job:
            self.root.after_cancel(self.job)
        colors = {"success": (P["success"], "✓"), "error": (P["danger"], "!"), "info": (P["sidebar"], "i")}
        color, glyph = colors.get(kind, colors["info"])
        self.frame = tk.Frame(self.root, bg=color, padx=16, pady=10)
        tk.Label(self.frame, text=glyph, bg=color, fg="#FFFFFF", font=(None, 11, "bold")).pack(side="left", padx=(0, 10))
        tk.Label(self.frame, text=message, bg=color, fg="#FFFFFF", wraplength=420, justify="left").pack(side="left")
        self.frame.place(relx=1.0, rely=1.0, x=-24, y=-24, anchor="se")
        self.frame.lift()
        self.job = self.root.after(3200 if kind != "error" else 5000, self.hide)

    def hide(self) -> None:
        if self.frame is not None:
            self.frame.destroy()
            self.frame = None
        self.job = None
