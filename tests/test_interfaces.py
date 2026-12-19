"""End-to-end checks of the terminal menu and the window."""

import contextlib
import io
import os
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from library_system.cli import CLI
from library_system.library import Library
from library_system.storage import Storage, open_library

NOW = datetime(2024, 12, 20, 9, 0)


def scripted(answers):
    feed = iter(answers)
    return lambda _prompt="": next(feed)


class CLITests(unittest.TestCase):
    def test_full_session(self):
        lib = Library(clock=lambda: NOW)
        answers = [
            "y", "Ralph", "", "",                                  # sign the visitor log with defaults
            "1", "Berserk", "Kentaro Miura", "25 Aug 1989",       # add book
            "1", "Sigma", "Andrew", "31 Feb 2010", "10 Mar 2010",  # bad date is re-asked
            "7", "bers", "B1", "Jonin", "", "", "",               # borrow
            "8", "BR1", "", "",                                    # return
            "2", "sigma", "B2", "", "Andrew T.", "",              # edit
            "3", "sigma", "B2", "y",                               # delete
            "abc",                                                 # invalid choice
            "14",                                                  # exit
        ]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            CLI(lib, scripted(answers)).run()
        text = out.getvalue()
        self.assertIn("is not a valid date", text)
        self.assertIn("Invalid choice", text)
        self.assertEqual(list(lib.books), ["B1"])
        self.assertFalse(lib.loans["BR1"].is_active)
        self.assertEqual(lib.books["B1"].author, "Kentaro Miura")
        self.assertEqual([e.purpose.value for e in lib.log_entries()], ["return", "borrow", "visit"])

    def test_refusals_are_printed_not_raised(self):
        lib = Library(clock=lambda: NOW)
        lib.add_book("Berserk", "Miura", date(1989, 8, 25))
        lib.borrow_book("B1", "Ralph")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            CLI(lib, scripted(["n", "4", "y", "14"])).run()   # delete all while a book is out
        self.assertIn("still on loan", out.getvalue())
        self.assertIn("B1", lib.books)


@unittest.skipUnless(os.environ.get("DISPLAY"), "needs a display (run under xvfb-run)")
class GUITests(unittest.TestCase):
    def test_pages_build_and_dialogs_submit(self):
        try:
            from library_system.gui import App
        except ImportError as exc:
            self.skipTest(f"tkinter missing: {exc}")
        with tempfile.TemporaryDirectory() as tmp:
            storage = Storage(Path(tmp) / "data")
            lib, _ = open_library(storage, clock=lambda: NOW, legacy_dir=Path(tmp))
            app = App(lib, storage, ask_visit=False)
            try:
                for key in app.pages:
                    app.show(key)
                    app.update()
                app.add_book_dialog()
                dialog = app.winfo_children()[-1]
                dialog.vars["title"].set("Berserk")
                dialog.vars["author"].set("Miura")
                dialog.vars["published"].set("31 Feb 1989")
                dialog._submit()
                self.assertIn("not a valid date", dialog.error.cget("text"))
                dialog.vars["published"].set("25 Aug 1989")
                dialog._submit()
                self.assertEqual(lib.books["B1"].title, "Berserk")

                app.lend_dialog("B1")
                dialog = app.winfo_children()[-1]
                dialog.vars["borrower"].set("Ralph")
                dialog._submit()
                self.assertEqual(lib.book_status("B1"), "On loan")

                app.show("books")
                app.pages["books"].query.set("zzz")
                self.assertEqual(app.pages["books"].table.tree.get_children(), ())
                app.update()

                reloaded = Library(clock=lambda: NOW)
                storage.load_into(reloaded)
                self.assertEqual(len(reloaded.loans), 1)   # autosaved
            finally:
                app.destroy()


if __name__ == "__main__":
    unittest.main()
