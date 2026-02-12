#!/usr/bin/env python3
"""
Browser Detection Utility

Standalone script that scans the current system for installed browsers
compatible with Cypress and prints the results.

Usage:
    python scripts/detect_browsers.py
    python scripts/detect_browsers.py --json
    python scripts/detect_browsers.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from src.browser.detect import detect_browsers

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
        "--json",
        action="store_true",
        dest="output_json",
        help="Output results as JSON",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info("Scanning for installed browsers...")
    browsers = detect_browsers()

    if args.output_json:
        data = [
            {
                "name": b.name,
                "family": b.family,
                "channel": b.channel,
                "display_name": b.display_name,
                "version": b.version,
                "major_version": b.major_version,
                "path": b.path,
                "unsupported_version": b.unsupported_version,
                "warning": b.warning,
            }
            for b in browsers
        ]
        print(json.dumps(data, indent=2))
    else:
        if not browsers:
            print("No browsers detected.")
            return 0

        print(f"\nDetected {len(browsers)} browser(s):\n")
        for b in browsers:
            status = " [UNSUPPORTED]" if b.unsupported_version else ""
            print(f"  {b.display_name:<20} {b.version:<20} {b.family:<12} {b.path}{status}")
            if b.warning:
                print(f"    WARNING: {b.warning}")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
