"""Colours, fonts and ttk styles for the GUI: a warm, paper-and-ink library look."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

PALETTE = {
    "bg": "#F6F1E7",          # paper
    "surface": "#FFFDF8",     # cards
    "sidebar": "#1F3A33",     # deep library green
    "sidebar_hover": "#2B4C43",
    "sidebar_active": "#355C51",
    "sidebar_text": "#D9E4DF",
    "ink": "#2A2420",         # main text
    "muted": "#7A6F63",
    "line": "#E6DDCC",
    "accent": "#B5651D",      # leather / brass
    "accent_hover": "#9C5416",
    "accent_soft": "#F3E3D1",
    "success": "#3E7C59",
    "success_soft": "#E1EFE6",
    "warning": "#B7791F",
    "warning_soft": "#FBEFD5",
    "danger": "#B3412E",
    "danger_soft": "#F7E0DB",
    "row_alt": "#FAF6EE",
    "select": "#E9D6BF",
}


def _pick_family(root: tk.Misc, candidates: tuple[str, ...]) -> str:
    available = set(tkfont.families(root))
    return next((f for f in candidates if f in available), "TkDefaultFont")


class Fonts:
    def __init__(self, root: tk.Misc) -> None:
        sans = _pick_family(root, ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "Ubuntu", "Noto Sans", "DejaVu Sans", "Helvetica"))
        serif = _pick_family(root, ("Georgia", "Palatino Linotype", "Book Antiqua", "DejaVu Serif", "Noto Serif", "Times New Roman", "Times"))
        self.sans, self.serif = sans, serif
        self.body = (sans, 10)
        self.body_bold = (sans, 10, "bold")
        self.small = (sans, 9)
        self.small_bold = (sans, 9, "bold")
        self.nav = (sans, 11)
        self.title = (serif, 22, "bold")
        self.heading = (serif, 15, "bold")
        self.brand = (serif, 15, "bold")
        self.stat = (serif, 26, "bold")


def apply_theme(root: tk.Tk) -> Fonts:
    fonts = Fonts(root)
    p = PALETTE
    root.configure(bg=p["bg"])
    # Named fonts rather than option_add("*Font"): an option-database font
    # would override the per-style fonts of ttk labels.
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(name, root).configure(family=fonts.sans, size=10)
    root.option_add("*TCombobox*Listbox.background", p["surface"])
    root.option_add("*TCombobox*Listbox.selectBackground", p["select"])
    root.option_add("*TCombobox*Listbox.selectForeground", p["ink"])

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=p["bg"], foreground=p["ink"], font=fonts.body,
                    bordercolor=p["line"], lightcolor=p["line"], darkcolor=p["line"],
                    troughcolor=p["bg"], focuscolor=p["accent"])
    style.configure("TFrame", background=p["bg"])
    style.configure("Card.TFrame", background=p["surface"])
    style.configure("TLabel", background=p["bg"], foreground=p["ink"])
    style.configure("Card.TLabel", background=p["surface"])
    style.configure("Muted.TLabel", foreground=p["muted"])
    style.configure("CardMuted.TLabel", background=p["surface"], foreground=p["muted"], font=fonts.small)
    style.configure("Title.TLabel", font=fonts.title)
    style.configure("Subtitle.TLabel", foreground=p["muted"])
    style.configure("Heading.TLabel", background=p["surface"], font=fonts.heading)
    style.configure("Field.TLabel", background=p["surface"], foreground=p["muted"], font=fonts.small_bold)
    style.configure("Error.TLabel", background=p["surface"], foreground=p["danger"], font=fonts.small)

    # Buttons
    style.configure("Accent.TButton", background=p["accent"], foreground="#FFFFFF", borderwidth=0,
                    focusthickness=0, padding=(16, 8), font=fonts.body_bold)
    style.map("Accent.TButton", background=[("disabled", p["line"]), ("pressed", p["accent_hover"]), ("active", p["accent_hover"])],
              foreground=[("disabled", p["muted"])])
    style.configure("TButton", background=p["surface"], foreground=p["ink"], borderwidth=1,
                    bordercolor=p["line"], focusthickness=0, padding=(14, 7))
    style.map("TButton", background=[("disabled", p["bg"]), ("pressed", p["accent_soft"]), ("active", p["accent_soft"])],
              foreground=[("disabled", p["muted"])])
    style.configure("Danger.TButton", background=p["surface"], foreground=p["danger"], borderwidth=1,
                    bordercolor=p["danger_soft"], focusthickness=0, padding=(14, 7))
    style.map("Danger.TButton", background=[("disabled", p["bg"]), ("active", p["danger_soft"])],
              foreground=[("disabled", p["muted"])])

    # Inputs
    style.configure("TEntry", fieldbackground=p["surface"], foreground=p["ink"], padding=(8, 6),
                    bordercolor=p["line"], lightcolor=p["line"], darkcolor=p["line"], insertcolor=p["ink"])
    style.map("TEntry", bordercolor=[("focus", p["accent"])], lightcolor=[("focus", p["accent"])])
    style.configure("Invalid.TEntry", fieldbackground=p["danger_soft"], bordercolor=p["danger"])
    style.configure("TCombobox", fieldbackground=p["surface"], background=p["surface"], foreground=p["ink"],
                    padding=(8, 5), arrowcolor=p["muted"], bordercolor=p["line"])
    style.map("TCombobox", fieldbackground=[("readonly", p["surface"])], selectbackground=[("readonly", p["surface"])],
              selectforeground=[("readonly", p["ink"])], bordercolor=[("focus", p["accent"])])

    # Tables
    style.configure("Treeview", background=p["surface"], fieldbackground=p["surface"], foreground=p["ink"],
                    rowheight=32, borderwidth=0, font=fonts.body)
    style.map("Treeview", background=[("selected", p["select"])], foreground=[("selected", p["ink"])])
    style.configure("Treeview.Heading", background=p["bg"], foreground=p["muted"], font=fonts.small_bold,
                    borderwidth=0, relief="flat", padding=(8, 8))
    style.map("Treeview.Heading", background=[("active", p["line"])])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure("Vertical.TScrollbar", background=p["line"], troughcolor=p["surface"], borderwidth=0,
                    arrowcolor=p["muted"], gripcount=0)
    style.map("Vertical.TScrollbar", background=[("active", p["muted"])])

    # Segmented filter (radio buttons drawn as pills)
    style.configure("Pill.TRadiobutton", background=p["bg"], foreground=p["muted"], padding=(12, 5),
                    indicatorsize=0, indicatormargin=0, borderwidth=0, focusthickness=0)
    style.layout("Pill.TRadiobutton", [("Radiobutton.padding", {"sticky": "nswe", "children": [
        ("Radiobutton.label", {"sticky": "nswe"})]})])
    style.map("Pill.TRadiobutton", background=[("selected", p["sidebar"]), ("active", p["line"])],
              foreground=[("selected", "#FFFFFF")])
    return fonts
