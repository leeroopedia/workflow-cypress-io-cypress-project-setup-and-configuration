"""Tests for configuration validation."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.validation.validators import (
    ValidationError,
    is_boolean,
    is_number,
    is_positive_number,
    is_string,
    is_fully_qualified_url,
    is_one_of,
    validate_any,
    validate_config,
)
from src.validation.browser_validators import validate_browser, validate_browser_list


class TestAtomicValidators:
    def test_is_boolean_true(self) -> None:
        assert is_boolean("key", True) is True
        assert is_boolean("key", False) is True

    def test_is_boolean_false(self) -> None:
        result = is_boolean("key", "yes")
        assert isinstance(result, ValidationError)
        assert result.expected_type == "a boolean"

    def test_is_number_valid(self) -> None:
        assert is_number("key", 42) is True
        assert is_number("key", 3.14) is True

    def test_is_number_rejects_bool(self) -> None:
        result = is_number("key", True)
        assert isinstance(result, ValidationError)

    def test_is_positive_number(self) -> None:
        assert is_positive_number("key", 1) is True
        result = is_positive_number("key", -1)
        assert isinstance(result, ValidationError)
        result = is_positive_number("key", 0)
        assert isinstance(result, ValidationError)

    def test_is_string(self) -> None:
        assert is_string("key", "hello") is True
        result = is_string("key", 42)
        assert isinstance(result, ValidationError)

    def test_is_fully_qualified_url_valid(self) -> None:
        assert is_fully_qualified_url("key", "http://localhost:3000") is True
        assert is_fully_qualified_url("key", "https://example.com") is True
        assert is_fully_qualified_url("key", "") is True  # empty is allowed

    def test_is_fully_qualified_url_invalid(self) -> None:
        result = is_fully_qualified_url("key", "not-a-url")
        assert isinstance(result, ValidationError)


class TestComposedValidators:
    def test_is_one_of(self) -> None:
        validator = is_one_of("a", "b", "c")
        assert validator("key", "a") is True
        result = validator("key", "d")
        assert isinstance(result, ValidationError)

    def test_validate_any(self) -> None:
        validator = validate_any(is_string, is_boolean)
        assert validator("key", "hello") is True
        assert validator("key", True) is True
        result = validator("key", 42)
        assert isinstance(result, ValidationError)


class TestValidateConfig:
    def test_valid_config(self) -> None:
        config = {
            "viewportWidth": 1000,
            "viewportHeight": 660,
            "video": True,
            "defaultCommandTimeout": 4000,
            "baseUrl": "http://localhost:3000",
        }
        errors = validate_config(config)
        assert len(errors) == 0

    def test_invalid_viewport(self) -> None:
        config = {"viewportWidth": "not-a-number"}
        errors = validate_config(config)
        assert len(errors) == 1
        assert errors[0].key == "viewportWidth"

    def test_unknown_keys_allowed(self) -> None:
        config = {"customKey": "anything"}
        errors = validate_config(config)
        assert len(errors) == 0


class TestBrowserValidation:
    def test_valid_browser(self) -> None:
        browser = {
            "name": "chrome",
            "family": "chromium",
            "display_name": "Chrome",
            "version": "120.0.0.0",
            "path": "/usr/bin/google-chrome",
            "major_version": "120",
        }
        assert validate_browser(browser) is True

    def test_missing_field(self) -> None:
        browser = {"name": "chrome"}
        result = validate_browser(browser)
        assert isinstance(result, ValidationError)

    def test_invalid_family(self) -> None:
        browser = {
            "name": "chrome",
            "family": "invalid",
            "display_name": "Chrome",
            "version": "120.0.0.0",
            "path": "/usr/bin/google-chrome",
            "major_version": "120",
        }
        result = validate_browser(browser)
        assert isinstance(result, ValidationError)

    def test_valid_browser_list(self) -> None:
        browsers = [
            {
                "name": "chrome",
                "family": "chromium",
                "display_name": "Chrome",
                "version": "120.0.0.0",
                "path": "/usr/bin/google-chrome",
                "major_version": "120",
            }
        ]
        assert validate_browser_list(browsers) is True

    def test_empty_browser_list(self) -> None:
        result = validate_browser_list([])
        assert isinstance(result, ValidationError)
