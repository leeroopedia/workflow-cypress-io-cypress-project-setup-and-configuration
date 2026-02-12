"""
Cross-platform browser detection.

Scans the system for installed browsers compatible with Cypress.  On
Linux, detection tries each known binary via ``shutil.which`` and reads
version output.  On macOS, it uses the application bundle identifier.
On Windows, it checks known file-system paths and the registry.
"""

import logging
import platform
import re
import shutil
import subprocess
from typing import Optional

from src.browser.known_browsers import KNOWN_BROWSERS, BrowserDefinition, FoundBrowser

logger = logging.getLogger(__name__)


def detect_browsers(
    goal_browsers: list[BrowserDefinition] | None = None,
) -> list[FoundBrowser]:
    """Detect installed browsers on the current platform.

    Iterates over known browser definitions and attempts to locate and
    version each one using platform-specific strategies.

    Args:
        goal_browsers: Restrict detection to these definitions.
            Defaults to ``KNOWN_BROWSERS``.

    Returns:
        List of ``FoundBrowser`` instances for each detected browser.
    """
    browsers_to_check = goal_browsers or KNOWN_BROWSERS
    detected: list[FoundBrowser] = []
    current_platform = platform.system().lower()

    for browser_def in browsers_to_check:
        if browser_def.bundled:
            found = _detect_bundled(browser_def)
            if found:
                detected.append(found)
            continue

        found_list = _check_browser(browser_def, current_platform)
        detected.extend(found_list)

    detected = _remove_duplicates(detected)
    logger.info("Detected %d browser(s)", len(detected))
    return detected


def _check_browser(
    browser_def: BrowserDefinition,
    current_platform: str,
) -> list[FoundBrowser]:
    """Attempt to detect a single browser definition."""
    results: list[FoundBrowser] = []

    if current_platform == "linux":
        for binary in browser_def.linux_binaries:
            found = _detect_linux_binary(browser_def, binary)
            if found:
                results.append(found)
    elif current_platform == "darwin":
        found = _detect_darwin(browser_def)
        if found:
            results.append(found)
    elif current_platform == "windows":
        found = _detect_windows(browser_def)
        if found:
            results.append(found)
    else:
        logger.debug("Unsupported platform for browser detection: %s", current_platform)

    return results


def _detect_linux_binary(
    browser_def: BrowserDefinition,
    binary_name: str,
) -> Optional[FoundBrowser]:
    """Detect a browser by looking up a binary on Linux."""
    path = shutil.which(binary_name)
    if not path:
        return None

    version = _get_version_from_binary(path, browser_def.version_regex)
    if not version:
        logger.debug("Could not determine version for %s at %s", binary_name, path)
        return None

    major = version.split(".")[0]
    found = FoundBrowser(
        name=browser_def.name,
        family=browser_def.family,
        channel=browser_def.channel,
        display_name=browser_def.display_name,
        version=version,
        major_version=major,
        path=path,
    )

    _validate_version(browser_def, found)
    return found


def _detect_darwin(browser_def: BrowserDefinition) -> Optional[FoundBrowser]:
    """Detect a browser on macOS using application bundle identifiers."""
    if not browser_def.darwin_app_id:
        return None

    try:
        result = subprocess.run(
            [
                "mdfind",
                f"kMDItemCFBundleIdentifier == '{browser_def.darwin_app_id}'",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        app_path = result.stdout.strip().split("\n")[0]
        if not app_path:
            return None

        # Get version from the app bundle's Info.plist
        ver_result = subprocess.run(
            [
                "mdls",
                "-name",
                "kMDItemVersion",
                "-raw",
                app_path,
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        version_str = ver_result.stdout.strip()
        match = browser_def.version_regex.search(version_str)
        if not match:
            return None

        version = match.group(1)
        major = version.split(".")[0]
        # Resolve the actual binary path inside the .app bundle
        binary_path = f"{app_path}/Contents/MacOS/{browser_def.display_name.replace(' ', '')}"

        found = FoundBrowser(
            name=browser_def.name,
            family=browser_def.family,
            channel=browser_def.channel,
            display_name=browser_def.display_name,
            version=version,
            major_version=major,
            path=binary_path if not binary_path.endswith("/") else app_path,
        )
        _validate_version(browser_def, found)
        return found

    except (subprocess.TimeoutExpired, OSError, IndexError) as exc:
        logger.debug("macOS detection failed for %s: %s", browser_def.name, exc)
        return None


def _detect_windows(browser_def: BrowserDefinition) -> Optional[FoundBrowser]:
    """Detect a browser on Windows via known file-system paths."""
    import os

    common_paths = [
        os.path.expandvars(r"%ProgramFiles%"),
        os.path.expandvars(r"%ProgramFiles(x86)%"),
        os.path.expandvars(r"%LocalAppData%"),
    ]

    binary_map = {
        "chrome": r"Google\Chrome\Application\chrome.exe",
        "firefox": r"Mozilla Firefox\firefox.exe",
        "edge": r"Microsoft\Edge\Application\msedge.exe",
    }

    exe_rel = binary_map.get(browser_def.name)
    if not exe_rel:
        return None

    for base in common_paths:
        full_path = os.path.join(base, exe_rel)
        if os.path.isfile(full_path):
            version = _get_version_from_binary(full_path, browser_def.version_regex)
            if version:
                major = version.split(".")[0]
                found = FoundBrowser(
                    name=browser_def.name,
                    family=browser_def.family,
                    channel=browser_def.channel,
                    display_name=browser_def.display_name,
                    version=version,
                    major_version=major,
                    path=full_path,
                )
                _validate_version(browser_def, found)
                return found

    return None


def _detect_bundled(browser_def: BrowserDefinition) -> Optional[FoundBrowser]:
    """Return a placeholder for the bundled Electron browser.

    The Electron browser is always available when Cypress is installed, so
    we return a synthetic entry.
    """
    return FoundBrowser(
        name=browser_def.name,
        family=browser_def.family,
        channel=browser_def.channel,
        display_name=browser_def.display_name,
        version="bundled",
        major_version="bundled",
        path="electron",
    )


def _get_version_from_binary(
    binary_path: str,
    version_regex: re.Pattern,
) -> Optional[str]:
    """Run ``<binary> --version`` and extract the version number."""
    try:
        result = subprocess.run(
            [binary_path, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = result.stdout.strip()
        match = version_regex.search(output)
        if match:
            return match.group(1)
    except (subprocess.TimeoutExpired, OSError, FileNotFoundError) as exc:
        logger.debug("Version check failed for %s: %s", binary_path, exc)

    return None


def _validate_version(browser_def: BrowserDefinition, found: FoundBrowser) -> None:
    """Check minimum version requirements and set warnings if unsupported."""
    if browser_def.min_version is None:
        return

    try:
        major = int(found.major_version)
    except ValueError:
        return

    if major < browser_def.min_version:
        found.unsupported_version = True
        found.warning = (
            f"{found.display_name} {found.version} is not supported. "
            f"Cypress requires {found.display_name} >= {browser_def.min_version}."
        )
        logger.warning(found.warning)


def _remove_duplicates(browsers: list[FoundBrowser]) -> list[FoundBrowser]:
    """Remove duplicate browser entries, keeping the first occurrence."""
    seen: set[tuple[str, str, str]] = set()
    unique: list[FoundBrowser] = []

    for browser in browsers:
        key = (browser.name, browser.channel, browser.version)
        if key not in seen:
            seen.add(key)
            unique.append(browser)

    return unique
