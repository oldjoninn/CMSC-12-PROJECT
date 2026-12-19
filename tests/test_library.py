import unittest
from datetime import date, datetime, time, timedelta

from library_system.library import DEFAULT_LOAN_DAYS, Library, LibraryError
from library_system.models import Purpose

NOW = datetime(2024, 12, 16, 10, 30)
TODAY = NOW.date()


def make_library() -> Library:
    return Library(clock=lambda: NOW)


class BookTests(unittest.TestCase):
    def setUp(self):
        self.lib = make_library()
        self.book = self.lib.add_book("  Berserk ", "Kentaro  Miura", date(1989, 8, 25))

    def test_add_trims_and_numbers(self):
        self.assertEqual(self.book.book_id, "B1")
        self.assertEqual(self.book.title, "Berserk")
        self.assertEqual(self.book.author, "Kentaro Miura")
        self.assertEqual(self.lib.book_status("B1"), "Available")

    def test_ids_are_never_reused_after_delete(self):
        # v1 bug: deleting B1 then adding gave a new book the ID of an existing one.
        second = self.lib.add_book("Sigma", "Andrew", date(2010, 3, 10))
        self.lib.delete_book("B1")
        third = self.lib.add_book("Third", "Author", date(2000, 1, 1))
        self.assertEqual((second.book_id, third.book_id), ("B2", "B3"))
        self.assertEqual(self.lib.books["B2"].title, "Sigma")

    def test_rejects_blank_fields_and_future_dates(self):
        with self.assertRaises(LibraryError):
            self.lib.add_book("   ", "Someone", date(2000, 1, 1))
        with self.assertRaises(LibraryError):
            self.lib.add_book("Title", "", date(2000, 1, 1))
        with self.assertRaises(LibraryError):
            self.lib.add_book("Title", "Someone", TODAY + timedelta(days=1))

    def test_edit(self):
        self.lib.edit_book("B1", "Berserk Deluxe", "Miura", date(2018, 1, 1))
        self.assertEqual(self.lib.books["B1"].title, "Berserk Deluxe")
        with self.assertRaises(LibraryError):
            self.lib.edit_book("B99", "x", "y", date(2000, 1, 1))

    def test_cannot_delete_a_book_on_loan(self):
        self.lib.borrow_book("B1", "Ralph")
        with self.assertRaises(LibraryError):
            self.lib.delete_book("B1")
        with self.assertRaises(LibraryError):
            self.lib.delete_all_books()
        self.assertIn("B1", self.lib.books)

    def test_delete_all(self):
        self.lib.add_book("Sigma", "Andrew", date(2010, 3, 10))
        self.assertEqual(self.lib.delete_all_books(), 2)
        self.assertEqual(self.lib.books, {})

    def test_search_matches_title_author_and_id_case_insensitively(self):
        self.lib.add_book("Sigma", "Andrew", date(2010, 3, 10))
        self.assertEqual([b.book_id for b in self.lib.search_books("MIURA")], ["B1"])
        self.assertEqual([b.book_id for b in self.lib.search_books("sig")], ["B2"])
        self.assertEqual([b.book_id for b in self.lib.search_books("b2")], ["B2"])
        self.assertEqual(len(self.lib.search_books("")), 2)

    def test_search_by_status(self):
        self.lib.add_book("Sigma", "Andrew", date(2010, 3, 10))
        self.lib.borrow_book("B2", "Ralph")
        self.assertEqual([b.book_id for b in self.lib.search_books(status="On loan")], ["B2"])
        self.assertEqual([b.book_id for b in self.lib.search_books(status="Available")], ["B1"])
        self.assertEqual([b.book_id for b in self.lib.borrowed_books()], ["B2"])


class LoanTests(unittest.TestCase):
    def setUp(self):
        self.lib = make_library()
        self.lib.add_book("Berserk", "Miura", date(1989, 8, 25))

    def test_borrow_defaults_and_logs(self):
        loan = self.lib.borrow_book("B1", "Ralph")
        self.assertEqual(loan.loan_id, "BR1")
        self.assertEqual(loan.borrowed_on, TODAY)
        self.assertEqual(loan.due_on, TODAY + timedelta(days=DEFAULT_LOAN_DAYS))
        log = self.lib.logs[loan.borrow_log_id]
        self.assertEqual((log.purpose, log.name, log.book_id, log.at), (Purpose.BORROW, "Ralph", "B1", time(10, 30)))
        self.assertEqual(self.lib.book_status("B1"), "On loan")

    def test_cannot_borrow_twice(self):
        self.lib.borrow_book("B1", "Ralph")
        with self.assertRaises(LibraryError):
            self.lib.borrow_book("B1", "Jonin")

    def test_rejects_bad_dates(self):
        with self.assertRaises(LibraryError):
            self.lib.borrow_book("B1", "Ralph", TODAY, TODAY - timedelta(days=1))
        with self.assertRaises(LibraryError):
            self.lib.borrow_book("B1", "Ralph", TODAY + timedelta(days=1))
        with self.assertRaises(LibraryError):
            self.lib.borrow_book("B9", "Ralph")
        self.assertEqual(self.lib.logs, {})  # a refused borrow writes nothing

    def test_return_closes_the_loan(self):
        loan = self.lib.borrow_book("B1", "Ralph", TODAY - timedelta(days=3))
        self.lib.return_book(loan.loan_id)
        self.assertFalse(loan.is_active)
        self.assertEqual(loan.returned_on, TODAY)
        self.assertEqual(self.lib.logs[loan.return_log_id].purpose, Purpose.RETURN)
        self.assertEqual(self.lib.book_status("B1"), "Available")
        with self.assertRaises(LibraryError):
            self.lib.return_book(loan.loan_id)
        # The book can go out again, under a new loan ID.
        self.assertEqual(self.lib.borrow_book("B1", "Jonin").loan_id, "BR2")

    def test_return_date_must_be_after_borrow(self):
        loan = self.lib.borrow_book("B1", "Ralph", TODAY - timedelta(days=1))
        with self.assertRaises(LibraryError):
            self.lib.return_book(loan.loan_id, TODAY - timedelta(days=2))

    def test_overdue(self):
        loan = self.lib.borrow_book("B1", "Ralph", TODAY - timedelta(days=20), TODAY - timedelta(days=6))
        self.assertTrue(loan.is_overdue(TODAY))
        self.assertEqual(loan.days_overdue(TODAY), 6)
        self.assertEqual(self.lib.book_status("B1"), "Overdue")
        self.assertEqual(self.lib.overdue_loans(), [loan])
        self.assertEqual(self.lib.stats().overdue, 1)

    def test_due_on_lists_only_books_still_out(self):
        due = TODAY + timedelta(days=2)
        first = self.lib.borrow_book("B1", "Ralph", TODAY, due)
        self.lib.add_book("Sigma", "Andrew", date(2010, 3, 10))
        self.lib.borrow_book("B2", "Jonin", TODAY, due + timedelta(days=1))
        self.assertEqual(self.lib.due_on(due), [first])
        self.lib.return_book(first.loan_id)
        self.assertEqual(self.lib.due_on(due), [])

    def test_deleted_book_keeps_its_history(self):
        loan = self.lib.borrow_book("B1", "Ralph")
        self.lib.return_book(loan.loan_id)
        self.lib.delete_book("B1")
        self.assertIn("deleted", self.lib.book_label("B1"))
        self.assertEqual(len(self.lib.all_loans()), 1)


class LogTests(unittest.TestCase):
    def test_visits_and_filters(self):
        lib = make_library()
        lib.log_visit("Ralph", TODAY, time(9, 0))
        lib.log_visit("Jonin", TODAY - timedelta(days=1), time(8, 0))
        lib.add_book("Berserk", "Miura", date(1989, 8, 25))
        lib.borrow_book("B1", "Ralph")
        self.assertEqual(len(lib.log_entries()), 3)
        self.assertEqual([e.name for e in lib.log_entries(TODAY)], ["Ralph", "Ralph"])
        self.assertEqual([e.log_id for e in lib.log_entries(purpose=Purpose.VISIT)], ["L1", "L2"])
        self.assertEqual(lib.stats().visits_today, 1)
        with self.assertRaises(LibraryError):
            lib.log_visit("  ")
        with self.assertRaises(LibraryError):
            lib.log_visit("Ralph", TODAY + timedelta(days=1))

    def test_on_change_fires_for_every_change(self):
        calls = []
        lib = Library(clock=lambda: NOW, on_change=calls.append)
        lib.add_book("Berserk", "Miura", date(1989, 8, 25))
        loan = lib.borrow_book("B1", "Ralph")
        lib.return_book(loan.loan_id)
        lib.log_visit("Jonin")
        self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
