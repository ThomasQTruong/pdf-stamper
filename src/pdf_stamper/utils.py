"""Utility functions for the PDF Stamper application.

This module provides validation utilities.
"""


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
