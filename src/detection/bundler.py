"""
Bundler detection for Cypress component testing.

Determines whether the project uses Vite, Webpack, or another bundler
by inspecting installed packages and configuration files.
"""

import logging
from pathlib import Path
from typing import Optional

from src.detection.framework import _collect_dependencies, _read_package_json

logger = logging.getLogger(__name__)

BUNDLER_PACKAGES = {
    "vite": {"package": "vite", "min_version": "2.0.0"},
    "webpack": {"package": "webpack", "min_version": "4.0.0"},
}

BUNDLER_CONFIG_FILES = {
    "vite": ["vite.config.ts", "vite.config.js", "vite.config.mts", "vite.config.mjs"],
    "webpack": ["webpack.config.js", "webpack.config.ts", "webpack.config.cjs"],
}


def detect_bundler(
    project_path: str,
    supported_bundlers: list[str] | None = None,
) -> Optional[str]:
    """Detect the bundler used by a project.

    First checks for bundler configuration files, then falls back to
    ``package.json`` dependency inspection.

    Args:
        project_path: Path to the project root.
        supported_bundlers: Restrict detection to these bundler types.
            When ``None``, all known bundlers are checked.

    Returns:
        The bundler type (``"vite"`` or ``"webpack"``), or ``None`` if
        detection fails.
    """
    project = Path(project_path).resolve()
    candidates = supported_bundlers or list(BUNDLER_PACKAGES.keys())

    # Phase 1: look for bundler config files
    for bundler_type in candidates:
        config_files = BUNDLER_CONFIG_FILES.get(bundler_type, [])
        for filename in config_files:
            if (project / filename).exists():
                logger.info("Detected %s bundler from config file %s", bundler_type, filename)
                return bundler_type

    # Phase 2: check package.json dependencies
    pkg_json = _read_package_json(project)
    if pkg_json is None:
        return None

    all_deps = _collect_dependencies(pkg_json)

    for bundler_type in candidates:
        info = BUNDLER_PACKAGES.get(bundler_type)
        if info and info["package"] in all_deps:
            logger.info("Detected %s bundler from package.json", bundler_type)
            return bundler_type

    logger.info("No bundler detected in %s", project)
    return None
