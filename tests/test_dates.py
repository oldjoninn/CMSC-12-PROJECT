import unittest
from datetime import date, time

from library_system.dates import format_date, format_time, parse_date, parse_time


class DateTests(unittest.TestCase):
    def test_accepts_common_formats(self):
        for text in ("9 Jan 2024", "09 jan 2024", "9 January 2024", "2024-01-09", "Jan 9, 2024", "  9   Jan 2024 "):
            with self.subTest(text=text):
                self.assertEqual(parse_date(text), date(2024, 1, 9))

    def test_rejects_impossible_dates(self):
        # v1 accepted these because it only checked 1 <= day <= 31.
        for text in ("31 Feb 2024", "30 Feb 2023", "0 Jan 2024", "9 Foo 2024", "", "yesterday"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_date(text)

    def test_leap_day(self):
        self.assertEqual(parse_date("29 Feb 2024"), date(2024, 2, 29))
        with self.assertRaises(ValueError):
            parse_date("29 Feb 2023")

    def test_format_round_trips(self):
        self.assertEqual(format_date(date(2024, 1, 9)), "9 Jan 2024")
        self.assertEqual(parse_date(format_date(date(2024, 12, 31))), date(2024, 12, 31))
        self.assertEqual(format_date(None), "—")


class TimeTests(unittest.TestCase):
    def test_accepts_common_formats(self):
        for text in ("08:30AM", "8:30 am", "08:30 AM", "8:30AM"):
            with self.subTest(text=text):
                self.assertEqual(parse_time(text), time(8, 30))
        self.assertEqual(parse_time("12:00PM"), time(12, 0))
        self.assertEqual(parse_time("12:00AM"), time(0, 0))
        self.assertEqual(parse_time("17:45"), time(17, 45))

    def test_rejects_bad_times(self):
        for text in ("13:00PM", "8:60AM", "830AM", "", "noon"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_time(text)

    def test_format(self):
        self.assertEqual(format_time(time(14, 5)), "02:05 PM")
        self.assertEqual(parse_time(format_time(time(14, 5))), time(14, 5))


if __name__ == "__main__":
    unittest.main()
