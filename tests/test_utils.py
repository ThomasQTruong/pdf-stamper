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
        self.assertEqual(parse_page_ranges(""), set())
        self.assertEqual(parse_page_ranges("   "), set())
        self.assertEqual(parse_page_ranges("5"), {5})
        self.assertEqual(parse_page_ranges("1-3, 5, 8, 10-14"), {1, 2, 3, 5, 8, 10, 11, 12, 13, 14})
        self.assertEqual(parse_page_ranges("3-1"), {1, 2, 3})
        self.assertEqual(parse_page_ranges("-1", total_pages=10), {10})
        self.assertEqual(parse_page_ranges("-3--1", total_pages=10), {8, 9, 10})
        self.assertEqual(parse_page_ranges("1--1", total_pages=5), {1, 2, 3, 4, 5})


if __name__ == "__main__":
    unittest.main()
