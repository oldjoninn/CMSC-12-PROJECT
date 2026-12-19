import tempfile
import unittest
from datetime import date, datetime, time
from pathlib import Path

from cryptography.fernet import Fernet

from library_system.library import Library
from library_system.models import Purpose
from library_system.storage import Storage, StorageError, open_library, parse_legacy

NOW = datetime(2024, 12, 20, 9, 0)

# The exact contents of v1's savefiles.dat, as committed in the v1 branch.
V1_SAVE = """B1,berserk,hirono,9 Jan 2020,Available,['\\'"\\\\\\'\\\\\\'"\\'']
B2,sigma,andrew,10 Mar 2010,Available,['\\'"\\\\\\'\\\\\\'"\\'']
L1,Ralph,5 Dec 2024,9:00AM,visit
L2,Ralph,10 Dec 2024,9:10AM,visit
L3,Ralph,14 Dec 2024,08:30AM,borrow
L4,Ralph,16 Dec 2024,08:30AM,return
L5,Jonin,9 Jan 2024,08:30AM,visit
L6,ralph,9 Jan 2024,08:30AM,visit
L7,ralph,9 Jan 2024,08:30AM,visit
B1,B1,L3,15 Dec 2024
"""


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.storage = Storage(self.dir / "data")

    def tearDown(self):
        self.tmp.cleanup()

    def sample(self) -> Library:
        lib = Library(clock=lambda: NOW)
        lib.add_book("Noli Me Tángere", "José Rizal", date(1887, 3, 21))
        lib.add_book("Commas, Quotes \"and\" Semicolons; OK", "A, B", date(2000, 1, 1))
        lib.log_visit("Ralph", NOW.date(), time(8, 30))
        loan = lib.borrow_book("B1", "Jonin")
        lib.return_book(loan.loan_id)
        lib.borrow_book("B2", "Donna")
        return lib

    def test_round_trip(self):
        original = self.sample()
        self.storage.save(original)
        loaded = Library(clock=lambda: NOW)
        self.assertTrue(self.storage.load_into(loaded))
        self.assertEqual(loaded.books, original.books)
        self.assertEqual(loaded.logs, original.logs)
        self.assertEqual(loaded.loans, original.loans)
        self.assertEqual(loaded.counters, original.counters)
        # Counters survive, so the next ID continues after the last one.
        self.assertEqual(loaded.add_book("New", "Author", date(2001, 1, 1)).book_id, "B3")

    def test_file_is_encrypted(self):
        self.storage.save(self.sample())
        raw = self.storage.data_file.read_bytes()
        self.assertNotIn(b"Rizal", raw)
        self.assertTrue(self.storage.key_file.exists())

    def test_load_never_writes(self):
        # v1 decrypted the save file in place on every load.
        self.storage.save(self.sample())
        before = self.storage.data_file.read_bytes()
        self.storage.load_into(Library(clock=lambda: NOW))
        self.assertEqual(self.storage.data_file.read_bytes(), before)

    def test_no_save_yet(self):
        self.assertFalse(self.storage.load_into(Library()))

    def test_wrong_key_is_reported_not_swallowed(self):
        self.storage.save(self.sample())
        self.storage.key_file.write_bytes(Fernet.generate_key())
        with self.assertRaises(StorageError):
            self.storage.load_into(Library())

    def test_missing_key_is_reported(self):
        self.storage.save(self.sample())
        self.storage.key_file.unlink()
        with self.assertRaises(StorageError):
            self.storage.load_into(Library())

    def test_no_temp_files_left_behind(self):
        self.storage.save(self.sample())
        self.storage.save(self.sample())
        self.assertEqual(sorted(p.name for p in self.storage.data_dir.iterdir()), ["filekey.key", "library.dat"])

    def test_open_library_autosaves(self):
        lib, notice = open_library(self.storage, clock=lambda: NOW, legacy_dir=self.dir)
        self.assertIsNone(notice)
        lib.add_book("Berserk", "Miura", date(1989, 8, 25))
        again, _ = open_library(self.storage, clock=lambda: NOW, legacy_dir=self.dir)
        self.assertEqual(again.books["B1"].title, "Berserk")


class LegacyImportTests(unittest.TestCase):
    def test_parses_v1_save(self):
        lib = Library(clock=lambda: NOW)
        parse_legacy(V1_SAVE, lib)
        self.assertEqual(sorted(lib.books), ["B1", "B2"])
        self.assertEqual(lib.books["B1"].published, date(2020, 1, 9))
        self.assertEqual(len(lib.logs), 7)
        self.assertEqual(lib.logs["L1"].at, time(9, 0))
        loan = lib.loans["BR1"]
        self.assertEqual((loan.book_id, loan.borrower, loan.borrowed_on, loan.due_on),
                         ("B1", "Ralph", date(2024, 12, 14), date(2024, 12, 15)))
        self.assertEqual((loan.returned_on, loan.return_log_id), (date(2024, 12, 16), "L4"))
        self.assertEqual(lib.logs["L4"].purpose, Purpose.RETURN)
        self.assertEqual(lib.counters, {"book": 2, "log": 7, "loan": 1})

    def test_open_library_imports_encrypted_v1_files_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            legacy = Path(tmp)
            key = Fernet.generate_key()
            (legacy / "filekey.key").write_bytes(key)
            (legacy / "savefiles.dat").write_bytes(Fernet(key).encrypt(V1_SAVE.encode()))
            storage = Storage(legacy / "data")
            lib, notice = open_library(storage, clock=lambda: NOW, legacy_dir=legacy)
            self.assertIn("Imported 2 books", notice)
            self.assertEqual(len(lib.books), 2)
            _again, notice = open_library(storage, clock=lambda: NOW, legacy_dir=legacy)
            self.assertIsNone(notice)

    def test_imports_plain_v1_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            legacy = Path(tmp)
            (legacy / "savefiles.dat").write_text(V1_SAVE)
            lib, notice = open_library(Storage(legacy / "data"), clock=lambda: NOW, legacy_dir=legacy)
            self.assertEqual(len(lib.logs), 7)


if __name__ == "__main__":
    unittest.main()
