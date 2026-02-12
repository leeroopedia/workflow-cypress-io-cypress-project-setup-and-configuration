#!/usr/bin/env python3
"""
Cypress Project Setup and Configuration

Run the complete Cypress first-time project setup workflow:

  1. Detect the project's framework and bundler
  2. Generate a cypress.config.{js,ts} file
  3. Scaffold support files and example specs
  4. Detect installed browsers
  5. Validate the resulting configuration

Usage:
    python scripts/setup.py --project ./my-app
    python scripts/setup.py --project ./my-app --testing-type component
    python scripts/setup.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Ensure the project root is on the Python path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from src.browser.detect import detect_browsers
from src.detection.bundler import detect_bundler
from src.detection.framework import detect_framework
from src.scaffolding.config_generator import generate_config
from src.scaffolding.support_files import scaffold_support_files
from src.utils.config_loader import load_config
from src.utils.env import get_cypress_env_vars
from src.validation.browser_validators import validate_browser_list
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
        "--project",
        default=".",
        help="Path to the target project directory (default: current directory)",
    )
    parser.add_argument(
        "--testing-type",
        choices=["e2e", "component"],
        default="e2e",
        help="Testing type to configure (default: e2e)",
    )
    parser.add_argument(
        "--language",
        choices=["js", "ts"],
        default=None,
        help="Config file language. Auto-detected if not specified.",
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:3000",
        help="Base URL for E2E testing (default: http://localhost:3000)",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to a custom default.yaml config file",
    )
    parser.add_argument(
        "--skip-browser-detection",
        action="store_true",
        help="Skip browser detection step",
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

    project_path = Path(args.project).resolve()
    if not project_path.is_dir():
        logger.error("Project directory does not exist: %s", project_path)
        return 1

    results: dict = {"project": str(project_path), "steps": {}}

    # Load workflow config
    workflow_config = load_config(args.config)
    logger.info("Loaded workflow configuration")

    # ── Step 1: Detect Framework and Bundler ─────────────────────────
    logger.info("Step 1/5: Detecting framework and bundler...")
    detection = detect_framework(str(project_path))
    language = args.language or detection.language

    bundler = detection.bundler
    if args.testing_type == "component" and bundler is None:
        bundler = detect_bundler(
            str(project_path),
            detection.framework.supported_bundlers if detection.framework else None,
        )

    results["steps"]["detection"] = {
        "framework": detection.framework.name if detection.framework else None,
        "framework_version": detection.framework.detected_version if detection.framework else None,
        "bundler": bundler,
        "language": language,
    }
    logger.info(
        "  Framework: %s | Bundler: %s | Language: %s",
        detection.framework.name if detection.framework else "none",
        bundler or "none",
        language,
    )

    # ── Step 2: Generate Configuration File ──────────────────────────
    logger.info("Step 2/5: Generating configuration file...")
    config_result = generate_config(
        project_path=str(project_path),
        testing_type=args.testing_type,
        language=language,
        framework=detection.framework.name if detection.framework else None,
        bundler=bundler,
        base_url=args.base_url,
    )

    results["steps"]["config"] = {
        "file": config_result.file_path,
        "status": config_result.status,
    }
    logger.info("  Config file: %s (%s)", config_result.file_path, config_result.status)

    # ── Step 3: Scaffold Support Files ───────────────────────────────
    logger.info("Step 3/5: Scaffolding support files...")
    created_files = scaffold_support_files(
        project_path=str(project_path),
        testing_type=args.testing_type,
        language=language,
    )

    results["steps"]["scaffold"] = {
        "files_created": created_files,
    }
    logger.info("  Created %d support file(s)", len(created_files))

    # ── Step 4: Detect Browsers ──────────────────────────────────────
    if not args.skip_browser_detection:
        logger.info("Step 4/5: Detecting installed browsers...")
        browsers = detect_browsers()

        browser_list_result = validate_browser_list(browsers)
        results["steps"]["browsers"] = {
            "detected": [
                {
                    "name": b.name,
                    "display_name": b.display_name,
                    "version": b.version,
                    "channel": b.channel,
                    "path": b.path,
                    "unsupported": b.unsupported_version,
                }
                for b in browsers
            ],
            "valid": browser_list_result is True,
        }
        for b in browsers:
            status = "UNSUPPORTED" if b.unsupported_version else "OK"
            logger.info("  %s %s (%s) [%s]", b.display_name, b.version, b.path, status)
    else:
        logger.info("Step 4/5: Browser detection skipped")
        results["steps"]["browsers"] = {"skipped": True}

    # ── Step 5: Validate Configuration ───────────────────────────────
    logger.info("Step 5/5: Validating configuration...")
    env_vars = get_cypress_env_vars()
    test_config = _build_test_config(args, workflow_config, env_vars)
    validation_errors = validate_config(test_config)

    results["steps"]["validation"] = {
        "errors": [
            {"key": e.key, "expected": e.expected_type, "value": str(e.value)}
            for e in validation_errors
        ],
        "valid": len(validation_errors) == 0,
    }

    if validation_errors:
        for err in validation_errors:
            logger.warning("  Validation error: %s — expected %s, got %r", err.key, err.expected_type, err.value)
    else:
        logger.info("  Configuration is valid")

    # ── Summary ──────────────────────────────────────────────────────
    if args.output_json:
        print(json.dumps(results, indent=2))
    else:
        _print_summary(results)

    return 0


def _build_test_config(
    args: argparse.Namespace,
    workflow_config: dict,
    env_vars: dict,
) -> dict:
    """Build a sample config dict from the workflow defaults for validation."""
    testing_defaults = workflow_config.get(args.testing_type, {})
    config: dict = {}

    key_map = {
        "base_url": "baseUrl",
        "spec_pattern": "specPattern",
        "viewport_width": "viewportWidth",
        "viewport_height": "viewportHeight",
        "default_command_timeout": "defaultCommandTimeout",
        "page_load_timeout": "pageLoadTimeout",
        "video": "video",
        "slow_test_threshold": "slowTestThreshold",
    }

    for yaml_key, cypress_key in key_map.items():
        if yaml_key in testing_defaults:
            config[cypress_key] = testing_defaults[yaml_key]

    # Override with env vars
    for key, value in env_vars.items():
        cypress_key = key.lower()
        for yk, ck in key_map.items():
            if ck.lower() == cypress_key:
                config[ck] = value
                break

    return config


def _print_summary(results: dict) -> None:
    """Print a human-readable summary of the setup results."""
    print("\n" + "=" * 60)
    print("  Cypress Project Setup — Complete")
    print("=" * 60)

    det = results["steps"].get("detection", {})
    print(f"\n  Framework:  {det.get('framework') or 'none detected'}")
    print(f"  Bundler:    {det.get('bundler') or 'none detected'}")
    print(f"  Language:   {det.get('language', 'js')}")

    cfg = results["steps"].get("config", {})
    print(f"\n  Config:     {cfg.get('file', 'N/A')} ({cfg.get('status', 'N/A')})")

    scf = results["steps"].get("scaffold", {})
    print(f"  Scaffolded: {len(scf.get('files_created', []))} file(s)")

    browsers = results["steps"].get("browsers", {})
    if browsers.get("skipped"):
        print("\n  Browsers:   skipped")
    else:
        detected = browsers.get("detected", [])
        print(f"\n  Browsers:   {len(detected)} detected")
        for b in detected:
            tag = " [UNSUPPORTED]" if b.get("unsupported") else ""
            print(f"    - {b['display_name']} {b['version']}{tag}")

    val = results["steps"].get("validation", {})
    if val.get("valid"):
        print("\n  Validation: PASSED")
    else:
        errors = val.get("errors", [])
        print(f"\n  Validation: {len(errors)} error(s)")
        for err in errors:
            print(f"    - {err['key']}: expected {err['expected']}")

    print("\n" + "=" * 60 + "\n")


if __name__ == "__main__":
    sys.exit(main())
