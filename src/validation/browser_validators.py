"""
Browser-specific validation functions.

Validates detected browser objects to ensure they have the required
fields and meet version constraints before being offered to the user.
"""

import logging
from typing import Any, Union

from src.validation.validators import ValidationError

logger = logging.getLogger(__name__)

BROWSER_FAMILIES = {"chromium", "firefox", "webkit"}

REQUIRED_BROWSER_FIELDS = {
    "name": str,
    "family": str,
    "display_name": str,
    "version": str,
    "path": str,
    "major_version": str,
}


def validate_browser(browser: Any) -> Union[bool, ValidationError]:
    """Validate a single browser object.

    Checks that all required fields are present and correctly typed, and
    that the ``family`` field is one of the supported browser families.

    Args:
        browser: A dictionary or ``FoundBrowser``-like object.

    Returns:
        ``True`` if valid, or a ``ValidationError`` describing the issue.
    """
    if isinstance(browser, dict):
        data = browser
    elif hasattr(browser, "__dict__"):
        data = vars(browser)
    else:
        return ValidationError(
            key="browser",
            value=browser,
            expected_type="a browser object",
        )

    for field_name, expected_type in REQUIRED_BROWSER_FIELDS.items():
        value = data.get(field_name)
        if value is None:
            return ValidationError(
                key=f"browser.{field_name}",
                value=None,
                expected_type=f"a {expected_type.__name__}",
                message=f"Missing required field '{field_name}' on browser object.",
            )
        if not isinstance(value, expected_type):
            return ValidationError(
                key=f"browser.{field_name}",
                value=value,
                expected_type=f"a {expected_type.__name__}",
            )

    family = data.get("family", "")
    if family not in BROWSER_FAMILIES:
        return ValidationError(
            key="browser.family",
            value=family,
            expected_type=f"one of {sorted(BROWSER_FAMILIES)}",
        )

    return True


def validate_browser_list(browsers: Any) -> Union[bool, ValidationError]:
    """Validate a list of browser objects.

    Args:
        browsers: Expected to be a list of browser objects.

    Returns:
        ``True`` if all entries are valid, or a ``ValidationError`` for the
        first invalid entry.
    """
    if not isinstance(browsers, list):
        return ValidationError(
            key="browsers",
            value=browsers,
            expected_type="an array of browser objects",
        )

    if len(browsers) == 0:
        return ValidationError(
            key="browsers",
            value=browsers,
            expected_type="a non-empty array of browser objects",
            message="At least one browser must be available.",
        )

    for i, browser in enumerate(browsers):
        result = validate_browser(browser)
        if result is not True:
            assert isinstance(result, ValidationError)
            result.key = f"browsers[{i}].{result.key}"
            return result

    return True
