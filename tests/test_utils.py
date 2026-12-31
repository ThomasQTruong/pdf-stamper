"""Unit tests for pdf_stamper.utils module."""

import unittest
from pdf_stamper.utils import validate_float, validate_int, parse_page_ranges


class TestUtils(unittest.TestCase):
    """Test suite for validation and parsing utilities."""

    def test_validate_float(self):
        """Test validate_float function."""
        self.assertTrue(validate_float(""))
        self.assertTrue(validate_float("123"))
        self.assertTrue(validate_float("12.34"))
        self.assertFalse(validate_float("abc"))
        self.assertFalse(validate_float("12.34.56"))

    def test_validate_int(self):
        """Test validate_int function."""
        self.assertTrue(validate_int(""))
        self.assertTrue(validate_int("123"))
        self.assertFalse(validate_int("12.34"))
        self.assertFalse(validate_int("abc"))

    def test_parse_page_ranges(self):
        """Test parse_page_ranges function with various inputs including ranges and negative pages."""
        self.assertEqual(parse_page_ranges("", 5), set())
        self.assertEqual(parse_page_ranges("   ", 5), set())
        self.assertEqual(parse_page_ranges("5", 5), {4})
        self.assertEqual(parse_page_ranges("1-3, 5, 8, 10-14", 20), {0, 1, 2, 4, 7, 9, 10, 11, 12, 13})
        self.assertEqual(parse_page_ranges("3-1", 3), {0, 1, 2})
        self.assertEqual(parse_page_ranges("-1", 10), {9})
        self.assertEqual(parse_page_ranges("-3--1", 10), {7, 8, 9})
        self.assertEqual(parse_page_ranges("1--1", 5), {0, 1, 2, 3, 4})
        self.assertEqual(parse_page_ranges("==", 5), set())
        self.assertEqual(parse_page_ranges(r"-5--1, -=, ==, /./,. ,, ,,,,,, 5, \True", 12), {4, 7, 8, 9, 10, 11})
        self.assertEqual(parse_page_ranges(r"5-", 12), set())
        self.assertEqual(parse_page_ranges(r"5,", 12), {4})
        self.assertEqual(parse_page_ranges(r"6--,", 12), set())
        self.assertEqual(parse_page_ranges(r"6--, --2, 6-4, --5,", 12), {3, 4, 5})
        self.assertEqual(parse_page_ranges(r"1-3-5", 7), set())
        self.assertEqual(parse_page_ranges(r"-1--3--5", 7), set())
        self.assertEqual(parse_page_ranges(r"-1--3-5", 7), set())
        self.assertEqual(parse_page_ranges(r"-1-3--5", 7), set())
        self.assertEqual(parse_page_ranges(r"-1-3-5-", 7), set())


if __name__ == "__main__":
    unittest.main()
