"""
Configuration validation functions.

Validates Cypress configuration values against their expected types
and constraints.  Mirrors the composable validator pattern used in
the real Cypress ``packages/config/src/validation.ts``.
"""

import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional, Union
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


@dataclass
class ValidationError:
    """Structured validation failure."""

    key: str
    value: Any
    expected_type: str
    message: str = ""


ValidationResult = Union[bool, ValidationError]
ValidatorFn = Callable[[str, Any], ValidationResult]

# ─── Atomic validators ───────────────────────────────────────────────


def is_boolean(key: str, value: Any) -> ValidationResult:
    """Validate that value is a boolean."""
    if isinstance(value, bool):
        return True
    return ValidationError(key=key, value=value, expected_type="a boolean")


def is_number(key: str, value: Any) -> ValidationResult:
    """Validate that value is a number (int or float, not bool)."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return True
    return ValidationError(key=key, value=value, expected_type="a number")


def is_positive_number(key: str, value: Any) -> ValidationResult:
    """Validate that value is a positive number."""
    result = is_number(key, value)
    if result is not True:
        return result
    if value <= 0:
        return ValidationError(
            key=key,
            value=value,
            expected_type="a positive number",
            message=f"Expected a positive number for '{key}', but got {value}.",
        )
    return True


def is_string(key: str, value: Any) -> ValidationResult:
    """Validate that value is a string."""
    if isinstance(value, str):
        return True
    return ValidationError(key=key, value=value, expected_type="a string")


def is_array(key: str, value: Any) -> ValidationResult:
    """Validate that value is a list."""
    if isinstance(value, list):
        return True
    return ValidationError(key=key, value=value, expected_type="an array")


def is_plain_object(key: str, value: Any) -> ValidationResult:
    """Validate that value is a plain dictionary."""
    if isinstance(value, dict):
        return True
    return ValidationError(key=key, value=value, expected_type="a plain object")


def is_string_or_array_of_strings(key: str, value: Any) -> ValidationResult:
    """Validate that value is a string or array of strings."""
    if isinstance(value, str):
        return True
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return True
    return ValidationError(key=key, value=value, expected_type="a string or array of strings")


def is_fully_qualified_url(key: str, value: Any) -> ValidationResult:
    """Validate that value is a fully-qualified URL (http or https)."""
    if not isinstance(value, str):
        return ValidationError(key=key, value=value, expected_type="a fully qualified URL")
    if not value:
        return True  # Empty string is allowed (optional URL)

    parsed = urlparse(value)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return True

    return ValidationError(
        key=key,
        value=value,
        expected_type="a fully qualified URL (starting with http:// or https://)",
    )


# ─── Composed validators ─────────────────────────────────────────────


def is_one_of(*allowed_values: Any) -> ValidatorFn:
    """Create a validator that checks if the value is one of the allowed values."""

    def validator(key: str, value: Any) -> ValidationResult:
        if value in allowed_values:
            return True
        return ValidationError(
            key=key,
            value=value,
            expected_type=f"one of {list(allowed_values)}",
        )

    return validator


def validate_any(*validators: ValidatorFn) -> ValidatorFn:
    """Create a validator that passes if any of the inner validators pass."""

    def combined(key: str, value: Any) -> ValidationResult:
        last_error: Optional[ValidationError] = None
        for validator in validators:
            result = validator(key, value)
            if result is True:
                return True
            last_error = result  # type: ignore[assignment]
        return last_error or ValidationError(key=key, value=value, expected_type="unknown")

    return combined


# ─── Config-level validation ──────────────────────────────────────────

# Map of config keys to their validator functions.
CONFIG_VALIDATORS: dict[str, ValidatorFn] = {
    # Boolean options
    "video": is_boolean,
    "screenshotOnRunFailure": is_boolean,
    "chromeWebSecurity": is_boolean,
    "watchForFileChanges": is_boolean,
    "waitForAnimations": is_boolean,
    "trashAssetsBeforeRuns": is_boolean,
    # Number options
    "defaultCommandTimeout": is_positive_number,
    "execTimeout": is_positive_number,
    "pageLoadTimeout": is_positive_number,
    "requestTimeout": is_positive_number,
    "responseTimeout": is_positive_number,
    "slowTestThreshold": is_positive_number,
    "viewportWidth": is_positive_number,
    "viewportHeight": is_positive_number,
    "animationDistanceThreshold": is_positive_number,
    "numTestsKeptInMemory": is_positive_number,
    "port": is_number,
    # String options
    "baseUrl": is_fully_qualified_url,
    "fileServerFolder": is_string,
    "fixturesFolder": validate_any(is_string, is_boolean),
    "supportFile": validate_any(is_string, is_boolean),
    "specPattern": is_string_or_array_of_strings,
    "excludeSpecPattern": is_string_or_array_of_strings,
    # Enum options
    "testIsolation": is_one_of(True, False, "on", "off", "legacy", "strict"),
}


def validate_config(config: dict[str, Any]) -> list[ValidationError]:
    """Validate a complete Cypress configuration object.

    Args:
        config: Configuration dictionary to validate.

    Returns:
        List of ``ValidationError`` instances. An empty list means the
        configuration is valid.
    """
    errors: list[ValidationError] = []

    for key, value in config.items():
        validator = CONFIG_VALIDATORS.get(key)
        if validator is None:
            continue  # Unknown keys are allowed (pass-through)

        result = validator(key, value)
        if result is not True:
            assert isinstance(result, ValidationError)
            logger.warning("Validation failed for %s: %s", key, result.expected_type)
            errors.append(result)

    return errors
