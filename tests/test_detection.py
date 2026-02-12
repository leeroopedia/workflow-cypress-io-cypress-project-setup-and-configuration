"""Tests for framework and bundler detection."""

import json
import tempfile
from pathlib import Path

import pytest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.detection.framework import detect_framework, detect_language
from src.detection.bundler import detect_bundler


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory."""
    return tmp_path


def _write_package_json(project: Path, deps: dict, dev_deps: dict | None = None) -> None:
    pkg = {"name": "test-project", "version": "1.0.0", "dependencies": deps}
    if dev_deps:
        pkg["devDependencies"] = dev_deps
    (project / "package.json").write_text(json.dumps(pkg), encoding="utf-8")


class TestDetectFramework:
    def test_detects_react(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"react": "^18.2.0", "react-dom": "^18.2.0"})
        result = detect_framework(str(tmp_project))
        assert result.framework is not None
        assert result.framework.name == "react"

    def test_detects_vue(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"vue": "^3.3.0"})
        result = detect_framework(str(tmp_project))
        assert result.framework is not None
        assert result.framework.name == "vue"

    def test_detects_next_as_template(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"next": "^13.0.0", "react": "^18.0.0"})
        result = detect_framework(str(tmp_project))
        assert result.framework is not None
        assert result.framework.name == "next"
        assert result.framework.category == "template"
        # Template frameworks set the bundler automatically
        assert result.bundler == "webpack"

    def test_no_framework_detected(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"express": "^4.18.0"})
        result = detect_framework(str(tmp_project))
        assert result.framework is None

    def test_no_package_json(self, tmp_project: Path) -> None:
        result = detect_framework(str(tmp_project))
        assert result.framework is None

    def test_old_version_not_detected(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"react": "^14.0.0"})
        result = detect_framework(str(tmp_project))
        assert result.framework is None


class TestDetectLanguage:
    def test_detects_ts_from_config_file(self, tmp_project: Path) -> None:
        (tmp_project / "cypress.config.ts").write_text("export default {}", encoding="utf-8")
        assert detect_language(tmp_project) == "ts"

    def test_detects_js_from_config_file(self, tmp_project: Path) -> None:
        (tmp_project / "cypress.config.js").write_text("module.exports = {}", encoding="utf-8")
        assert detect_language(tmp_project) == "js"

    def test_detects_ts_from_dependency(self, tmp_project: Path) -> None:
        pkg = {"devDependencies": {"typescript": "^5.0.0"}}
        assert detect_language(tmp_project, pkg) == "ts"

    def test_detects_ts_from_tsconfig(self, tmp_project: Path) -> None:
        (tmp_project / "tsconfig.json").write_text("{}", encoding="utf-8")
        assert detect_language(tmp_project) == "ts"

    def test_defaults_to_js(self, tmp_project: Path) -> None:
        assert detect_language(tmp_project) == "js"


class TestDetectBundler:
    def test_detects_vite_from_config(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {})
        (tmp_project / "vite.config.ts").write_text("export default {}", encoding="utf-8")
        assert detect_bundler(str(tmp_project)) == "vite"

    def test_detects_webpack_from_package(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"webpack": "^5.0.0"})
        assert detect_bundler(str(tmp_project)) == "webpack"

    def test_respects_supported_bundlers(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"vite": "^4.0.0", "webpack": "^5.0.0"})
        assert detect_bundler(str(tmp_project), supported_bundlers=["webpack"]) == "webpack"

    def test_no_bundler_detected(self, tmp_project: Path) -> None:
        _write_package_json(tmp_project, {"express": "^4.0.0"})
        assert detect_bundler(str(tmp_project)) is None
