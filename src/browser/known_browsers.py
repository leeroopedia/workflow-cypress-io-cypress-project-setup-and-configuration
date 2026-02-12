"""
Known browser definitions for Cypress.

Each entry describes a browser Cypress can detect and launch.
Platform-specific binary names and detection strategies are provided
for Linux, macOS, and Windows.
"""

import re
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class BrowserDefinition:
    """Definition of a known browser that Cypress can detect."""

    name: str
    family: str  # "chromium" or "firefox"
    channel: str  # "stable", "beta", "canary", "nightly", "dev"
    display_name: str
    version_regex: re.Pattern
    linux_binaries: list[str] = field(default_factory=list)
    darwin_app_id: str = ""
    windows_registry_key: str = ""
    min_version: Optional[int] = None
    bundled: bool = False


@dataclass
class FoundBrowser:
    """A browser detected on the current system."""

    name: str
    family: str
    channel: str
    display_name: str
    version: str
    major_version: str
    path: str
    custom: bool = False
    unsupported_version: bool = False
    warning: str = ""
    info: str = ""


# Version regex patterns
_CHROME_VERSION_RE = re.compile(r"(\d+\.\d+\.\d+\.\d+)")
_FIREFOX_VERSION_RE = re.compile(r"(\d+\.\d+(?:\.\d+)?)")
_EDGE_VERSION_RE = re.compile(r"(\d+\.\d+\.\d+\.\d+)")


KNOWN_BROWSERS: list[BrowserDefinition] = [
    # ── Chrome ──
    BrowserDefinition(
        name="chrome",
        family="chromium",
        channel="stable",
        display_name="Chrome",
        version_regex=_CHROME_VERSION_RE,
        linux_binaries=["google-chrome", "google-chrome-stable"],
        darwin_app_id="com.google.Chrome",
        windows_registry_key=r"SOFTWARE\Google\Chrome\BLBeacon",
    ),
    BrowserDefinition(
        name="chrome",
        family="chromium",
        channel="beta",
        display_name="Chrome Beta",
        version_regex=_CHROME_VERSION_RE,
        linux_binaries=["google-chrome-beta"],
        darwin_app_id="com.google.Chrome.beta",
        windows_registry_key=r"SOFTWARE\Google\Chrome Beta\BLBeacon",
    ),
    BrowserDefinition(
        name="chrome",
        family="chromium",
        channel="canary",
        display_name="Chrome Canary",
        version_regex=_CHROME_VERSION_RE,
        linux_binaries=["google-chrome-canary"],
        darwin_app_id="com.google.Chrome.canary",
        windows_registry_key=r"SOFTWARE\Google\Chrome SxS\BLBeacon",
    ),
    # ── Firefox ──
    BrowserDefinition(
        name="firefox",
        family="firefox",
        channel="stable",
        display_name="Firefox",
        version_regex=_FIREFOX_VERSION_RE,
        linux_binaries=["firefox"],
        darwin_app_id="org.mozilla.firefox",
        windows_registry_key=r"SOFTWARE\Mozilla\Mozilla Firefox",
        min_version=135,
    ),
    BrowserDefinition(
        name="firefox",
        family="firefox",
        channel="beta",
        display_name="Firefox Beta",
        version_regex=_FIREFOX_VERSION_RE,
        linux_binaries=["firefox-beta"],
        darwin_app_id="org.mozilla.firefox.beta",
    ),
    BrowserDefinition(
        name="firefox",
        family="firefox",
        channel="nightly",
        display_name="Firefox Nightly",
        version_regex=_FIREFOX_VERSION_RE,
        linux_binaries=["firefox-nightly"],
        darwin_app_id="org.mozilla.nightly",
    ),
    # ── Edge ──
    BrowserDefinition(
        name="edge",
        family="chromium",
        channel="stable",
        display_name="Edge",
        version_regex=_EDGE_VERSION_RE,
        linux_binaries=["microsoft-edge", "microsoft-edge-stable"],
        darwin_app_id="com.microsoft.edgemac",
        windows_registry_key=r"SOFTWARE\Microsoft\Edge\BLBeacon",
    ),
    BrowserDefinition(
        name="edge",
        family="chromium",
        channel="beta",
        display_name="Edge Beta",
        version_regex=_EDGE_VERSION_RE,
        linux_binaries=["microsoft-edge-beta"],
        darwin_app_id="com.microsoft.edgemac.Beta",
    ),
    BrowserDefinition(
        name="edge",
        family="chromium",
        channel="canary",
        display_name="Edge Canary",
        version_regex=_EDGE_VERSION_RE,
        linux_binaries=["microsoft-edge-canary"],
        darwin_app_id="com.microsoft.edgemac.Canary",
    ),
    # ── Electron (bundled) ──
    BrowserDefinition(
        name="electron",
        family="chromium",
        channel="stable",
        display_name="Electron",
        version_regex=_CHROME_VERSION_RE,
        bundled=True,
    ),
]
