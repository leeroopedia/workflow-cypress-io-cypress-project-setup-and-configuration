"""Framework and language detection for Cypress component testing."""

from src.detection.framework import detect_framework, detect_language
from src.detection.bundler import detect_bundler

__all__ = ["detect_framework", "detect_language", "detect_bundler"]
