#!/usr/bin/env python3
"""
Configuration Validator

Validates a Cypress configuration object (provided as JSON) against
the known rules and constraints.

Usage:
    python scripts/validate_config.py '{"viewportWidth": 1000, "video": true}'
    python scripts/validate_config.py --file cypress-config.json
    python scripts/validate_config.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from src.validation.validators import validate_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "config_json",
        nargs="?",
        default=None,
        help="Inline JSON configuration to validate",
    )
    parser.add_argument(
        "--file",
        default=None,
        help="Path to a JSON file containing configuration to validate",
    )
    args = parser.parse_args()

    if args.file:
        config_path = Path(args.file)
        if not config_path.exists():
            logger.error("File not found: %s", config_path)
            return 1
        config = json.loads(config_path.read_text(encoding="utf-8"))
    elif args.config_json:
        config = json.loads(args.config_json)
    else:
        parser.print_help()
        return 1

    logger.info("Validating configuration with %d key(s)...", len(config))
    errors = validate_config(config)

    if not errors:
        print("Configuration is valid.")
        return 0

    print(f"Found {len(errors)} validation error(s):\n")
    for err in errors:
        print(f"  {err.key}: expected {err.expected_type}, got {err.value!r}")
        if err.message:
            print(f"    {err.message}")
    print()

    return 1


if __name__ == "__main__":
    sys.exit(main())
