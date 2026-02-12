"""
Framework and language detection for Cypress component testing.

Analyzes a project's dependencies to identify the frontend framework
(React, Vue, Angular, Svelte) and determine whether the project uses
TypeScript or JavaScript.
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from packaging.version import Version

logger = logging.getLogger(__name__)


@dataclass
class FrameworkInfo:
    """Detected framework metadata."""

    name: str
    package: str
    detected_version: str
    supported_bundlers: list[str]
    category: str = "library"


@dataclass
class DetectionResult:
    """Result of framework and bundler detection."""

    framework: Optional[FrameworkInfo] = None
    bundler: Optional[str] = None
    language: str = "js"


# Frameworks ordered by detection priority (templates before libraries)
KNOWN_FRAMEWORKS = [
    {
        "name": "next",
        "package": "next",
        "min_version": "11.0.0",
        "category": "template",
        "supported_bundlers": ["webpack"],
    },
    {
        "name": "nuxt",
        "package": "nuxt",
        "min_version": "3.0.0",
        "category": "template",
        "supported_bundlers": ["webpack"],
    },
    {
        "name": "react",
        "package": "react",
        "min_version": "16.0.0",
        "category": "library",
        "supported_bundlers": ["vite", "webpack"],
    },
    {
        "name": "vue",
        "package": "vue",
        "min_version": "3.0.0",
        "category": "library",
        "supported_bundlers": ["vite", "webpack"],
    },
    {
        "name": "angular",
        "package": "@angular/core",
        "min_version": "13.0.0",
        "category": "library",
        "supported_bundlers": ["webpack"],
    },
    {
        "name": "svelte",
        "package": "svelte",
        "min_version": "3.0.0",
        "category": "library",
        "supported_bundlers": ["vite", "webpack"],
    },
]


def detect_framework(project_path: str) -> DetectionResult:
    """Detect the frontend framework used by a project.

    Examines ``package.json`` dependencies to identify the framework and
    its version.  Template frameworks (Next.js, Nuxt) are checked first
    because they imply both a framework and a bundler.

    Args:
        project_path: Absolute or relative path to the project root.

    Returns:
        A ``DetectionResult`` with the detected framework and language.
    """
    project = Path(project_path).resolve()
    pkg_json = _read_package_json(project)

    if pkg_json is None:
        logger.warning("No package.json found in %s", project)
        return DetectionResult()

    all_deps = _collect_dependencies(pkg_json)
    language = detect_language(project, pkg_json)

    # Phase 1: check template frameworks first
    for fw_def in KNOWN_FRAMEWORKS:
        if fw_def["category"] != "template":
            continue
        result = _check_framework(fw_def, all_deps)
        if result is not None:
            logger.info("Detected template framework: %s@%s", result.name, result.detected_version)
            return DetectionResult(
                framework=result,
                bundler=result.supported_bundlers[0],
                language=language,
            )

    # Phase 2: check library frameworks
    for fw_def in KNOWN_FRAMEWORKS:
        if fw_def["category"] != "library":
            continue
        result = _check_framework(fw_def, all_deps)
        if result is not None:
            logger.info("Detected library framework: %s@%s", result.name, result.detected_version)
            return DetectionResult(framework=result, language=language)

    logger.info("No recognized framework detected in %s", project)
    return DetectionResult(language=language)


def detect_language(project_root: Path, pkg_json: dict | None = None) -> str:
    """Detect whether the project uses TypeScript or JavaScript.

    Detection priority:
        1. Existing ``cypress.config.ts`` / ``cypress.config.mts``
        2. ``typescript`` in ``package.json`` dependencies
        3. Presence of ``tsconfig.json`` at the project root
        4. Default to ``js``

    Args:
        project_root: Resolved path to the project root.
        pkg_json: Parsed ``package.json`` contents, or ``None``.

    Returns:
        ``"ts"`` or ``"js"``.
    """
    # Check for existing TypeScript config file
    for ts_ext in ("ts", "mts"):
        if (project_root / f"cypress.config.{ts_ext}").exists():
            logger.debug("Detected TypeScript from existing cypress.config.%s", ts_ext)
            return "ts"

    for js_ext in ("js", "cjs", "mjs"):
        if (project_root / f"cypress.config.{js_ext}").exists():
            logger.debug("Detected JavaScript from existing cypress.config.%s", js_ext)
            return "js"

    # Check package.json for TypeScript dependency
    if pkg_json:
        all_deps = _collect_dependencies(pkg_json)
        if "typescript" in all_deps:
            logger.debug("Detected TypeScript from package.json dependency")
            return "ts"

    # Check for tsconfig.json
    if (project_root / "tsconfig.json").exists():
        logger.debug("Detected TypeScript from tsconfig.json")
        return "ts"

    return "js"


def _read_package_json(project: Path) -> dict | None:
    """Read and parse the project's package.json."""
    pkg_path = project / "package.json"
    if not pkg_path.exists():
        return None

    try:
        with open(pkg_path, "r", encoding="utf-8") as f:
            return json.loads(f.read())
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Failed to read package.json: %s", exc)
        return None


def _collect_dependencies(pkg_json: dict) -> dict[str, str]:
    """Merge all dependency sections from package.json into one mapping."""
    deps: dict[str, str] = {}
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps.update(pkg_json.get(section, {}))
    return deps


def _check_framework(
    fw_def: dict,
    all_deps: dict[str, str],
) -> Optional[FrameworkInfo]:
    """Check whether a single framework definition matches the project deps."""
    package = fw_def["package"]
    if package not in all_deps:
        return None

    version_spec = all_deps[package]
    detected_version = _extract_version(version_spec)

    if detected_version and not _satisfies_minimum(detected_version, fw_def["min_version"]):
        logger.debug(
            "%s@%s does not satisfy min version %s",
            package,
            detected_version,
            fw_def["min_version"],
        )
        return None

    return FrameworkInfo(
        name=fw_def["name"],
        package=package,
        detected_version=detected_version or version_spec,
        supported_bundlers=fw_def["supported_bundlers"],
        category=fw_def["category"],
    )


def _extract_version(spec: str) -> Optional[str]:
    """Extract a clean version string from an npm version specifier.

    Handles prefixes like ``^``, ``~``, ``>=``, and leading ``v``.
    """
    cleaned = spec.lstrip("^~>=<v ")
    # Take the first whitespace-delimited token
    cleaned = cleaned.split()[0] if cleaned else ""

    try:
        Version(cleaned)
        return cleaned
    except Exception:
        return None


def _satisfies_minimum(detected: str, minimum: str) -> bool:
    """Check if the detected version meets the minimum requirement."""
    try:
        return Version(detected) >= Version(minimum)
    except Exception:
        return True  # Assume compatible if version parsing fails
