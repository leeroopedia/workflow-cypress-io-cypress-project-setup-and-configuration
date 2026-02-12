"""
Environment variable handling for Cypress configuration.

Mirrors the Cypress convention of reading CYPRESS_* environment variables
and merging them into the resolved configuration with defined precedence.
"""

import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

CYPRESS_ENV_PREFIX = "CYPRESS_"
RESERVED_ENV_VARS = {"CYPRESS_INTERNAL_ENV"}
SPECIAL_ENV_VARS = {"RECORD_KEY"}


def get_cypress_env_vars(env: dict[str, str] | None = None) -> dict[str, Any]:
    """Extract CYPRESS_* environment variables.

    Strips the ``CYPRESS_`` prefix and coerces values where possible.
    Reserved internal variables are excluded.

    Args:
        env: Environment mapping. Defaults to ``os.environ``.

    Returns:
        Dictionary of extracted environment variables with the prefix removed.
    """
    source = env if env is not None else dict(os.environ)
    result: dict[str, Any] = {}

    for key, value in source.items():
        if key in RESERVED_ENV_VARS:
            continue

        if key.startswith(CYPRESS_ENV_PREFIX):
            short_key = key[len(CYPRESS_ENV_PREFIX):]
            result[short_key] = _coerce_value(value)
            logger.debug("Extracted env var %s=%s", short_key, _mask_if_special(short_key, value))

    return result


def parse_env(
    config_env: dict[str, Any] | None = None,
    env_file: dict[str, Any] | None = None,
    process_env: dict[str, Any] | None = None,
    cli_env: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Merge environment variables from all sources with defined precedence.

    Precedence (highest to lowest):
        1. CLI ``--env`` flags
        2. Process environment variables (``CYPRESS_*``)
        3. ``cypress.env.json`` file
        4. ``cypress.config`` ``env`` block

    Args:
        config_env: Environment variables from the config file ``env`` block.
        env_file: Environment variables from ``cypress.env.json``.
        process_env: Extracted ``CYPRESS_*`` process environment variables.
        cli_env: Environment variables passed via ``--env`` CLI flag.

    Returns:
        Merged environment dictionary with source tracking.
    """
    resolved: dict[str, dict[str, Any]] = {}

    sources = [
        ("config", config_env or {}),
        ("envFile", env_file or {}),
        ("env", process_env or {}),
        ("cli", cli_env or {}),
    ]

    for source_name, source_vars in sources:
        for key, value in source_vars.items():
            resolved[key] = {"value": value, "from": source_name}

    return {k: v["value"] for k, v in resolved.items()}


def _coerce_value(value: str) -> Any:
    """Attempt to coerce a string value to its natural Python type.

    Handles booleans, integers, floats, JSON arrays/objects, and falls back
    to the original string.
    """
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False

    try:
        return int(value)
    except ValueError:
        pass

    try:
        return float(value)
    except ValueError:
        pass

    if value.startswith(("{", "[")):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            pass

    return value


def _mask_if_special(key: str, value: str) -> str:
    """Mask sensitive values in log output."""
    if key.upper() in SPECIAL_ENV_VARS:
        return "****"
    return value
