"""Utility functions for the PDF Stamper application.

This module provides validation and parsing utilities.
"""

import re

RANGE_CHARS_RE = re.compile(r"^[0-9,\- ]*\Z")
RANGE_FINAL_RE = re.compile(r"^(?:[0-9,\- ]*[0-9])?\Z")


def validate_float(value: str) -> bool:
    """
    Checks if the user's input is a valid float.

    Args:
      value (str): the user's input to check.

    Returns:
      bool: True if the value is a valid float, False otherwise.
    """
    if value == "":
        return True
    try:
        float(value)
        return True
    except ValueError:
        return False


def validate_int(value: str) -> bool:
    """
    Checks if the user's input is a valid int.

    Args:
      value (str): the user's input to check.

    Returns:
      bool: True if the value is a valid int, False otherwise.
    """
    if value == "":
        return True
    try:
        int(value)
        return True
    except ValueError:
        return False


def validate_ranges(value: str) -> bool:
    """
    Checks if the user's input are valid ranges (multiple).

    Args:
      value (str): the user's input to check.

    Returns:
      bool: True if the value are valid ranges, False otherwise.
    """
    return bool(RANGE_CHARS_RE.match(value))


def validate_range(value: str) -> bool:
    """
    Checks if the user's input is a valid range (single).

    Args:
      value (str): the user's input to check.

    Returns:
      bool: True if the value is a valid range, False otherwise.
    """
    return bool(RANGE_FINAL_RE.match(value))


def parse_page_ranges(input_str: str, total_pages: int) -> set[int]:
    """
    Parses a page range string (e.g., '1-3, 5, 8, 10-14, -3--1') into a set of page numbers.

    Args:
      input_str (str): The string containing page numbers and ranges.
      total_pages (int): Total number of pages in the document (used for negative indices).

    Returns:
      set[int]: A set of integer page numbers.
    """
    pages = set()

    # Empty string or whitespace.
    if not input_str or not input_str.strip():
        return pages

    # Remove all whitespaces and split the string by commas.
    clean_str = re.sub(r"\s+", "", input_str)
    parts = clean_str.split(",")

    # For every section in the string.
    for part in parts:
        # Empty part.
        if not part:
            continue
        # Invalid part.
        if not validate_ranges(part):
            continue

        # If the part contains a hyphen, it's a range and/or negative.
        if "-" in part:
            # Does not conform to a valid range (i.e. "5-").
            if not validate_range(part):
                continue
            
            # Find separator hyphen's index (-1-5 = idx 2).
            sep_idx = -1
            if part.startswith("-"):
                for idx in range(1, len(part)):
                    if part[idx] == "-":
                        sep_idx = idx
                        break
            else:
                sep_idx = part.find("-")

            if sep_idx != -1:
                sub1 = part[:sep_idx]
                sub2 = part[sep_idx + 1:]
                if not validate_int(sub1) or not validate_int(sub2):
                    continue

                start = int(sub1)
                end = int(sub2)

                if start < 0:
                    start = total_pages + 1 + start
                if end < 0:
                    end = total_pages + 1 + end

                step = 1 if start <= end else -1
                pages.update(range(start - 1, end + step - 1, step))
            else:
                val = int(part)
                if val < 0:
                    val = total_pages + 1 + val
                pages.add(val - 1)
        # Not a range, add the page number to the set.
        else:
            val = int(part)
            if val < 0:
                val = total_pages + 1 + val
            pages.add(val - 1)
    return pages
