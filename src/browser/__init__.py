"""Browser detection and validation across platforms."""

from src.browser.detect import detect_browsers
from src.browser.known_browsers import KNOWN_BROWSERS

__all__ = ["detect_browsers", "KNOWN_BROWSERS"]
