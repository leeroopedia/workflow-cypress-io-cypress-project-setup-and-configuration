"""Tests for configuration scaffolding."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scaffolding.config_generator import generate_config
from src.scaffolding.support_files import scaffold_support_files


class TestGenerateConfig:
    def test_creates_e2e_js_config(self, tmp_path: Path) -> None:
        result = generate_config(
            project_path=str(tmp_path),
            testing_type="e2e",
            language="js",
        )
        assert result.status == "CREATED"
        assert (tmp_path / "cypress.config.js").exists()
        content = (tmp_path / "cypress.config.js").read_text()
        assert "defineConfig" in content
        assert "e2e:" in content
        assert "module.exports" in content

    def test_creates_e2e_ts_config(self, tmp_path: Path) -> None:
        result = generate_config(
            project_path=str(tmp_path),
            testing_type="e2e",
            language="ts",
        )
        assert result.status == "CREATED"
        assert (tmp_path / "cypress.config.ts").exists()
        content = (tmp_path / "cypress.config.ts").read_text()
        assert "import" in content
        assert "export default" in content

    def test_creates_component_config(self, tmp_path: Path) -> None:
        result = generate_config(
            project_path=str(tmp_path),
            testing_type="component",
            language="js",
            framework="react",
            bundler="vite",
        )
        assert result.status == "CREATED"
        content = (tmp_path / "cypress.config.js").read_text()
        assert "component:" in content
        assert '"react"' in content
        assert '"vite"' in content

    def test_adds_to_existing_config(self, tmp_path: Path) -> None:
        # First, create an e2e config
        generate_config(str(tmp_path), "e2e", "js")
        # Then add component
        result = generate_config(
            str(tmp_path), "component", "js", framework="react", bundler="vite"
        )
        assert result.status == "ADDED"
        content = (tmp_path / "cypress.config.js").read_text()
        assert "e2e:" in content
        assert "component:" in content

    def test_already_exists(self, tmp_path: Path) -> None:
        generate_config(str(tmp_path), "e2e", "js")
        result = generate_config(str(tmp_path), "e2e", "js")
        assert result.status == "ALREADY_EXISTS"


class TestScaffoldSupportFiles:
    def test_scaffolds_e2e_files(self, tmp_path: Path) -> None:
        created = scaffold_support_files(str(tmp_path), "e2e", "js")
        assert len(created) == 3  # support, fixture, spec
        assert (tmp_path / "cypress" / "support" / "e2e.js").exists()
        assert (tmp_path / "cypress" / "fixtures" / "example.json").exists()
        assert (tmp_path / "cypress" / "e2e" / "spec.cy.js").exists()

    def test_scaffolds_component_files(self, tmp_path: Path) -> None:
        created = scaffold_support_files(str(tmp_path), "component", "ts")
        assert len(created) == 2  # support, index html
        assert (tmp_path / "cypress" / "support" / "component.ts").exists()
        assert (tmp_path / "cypress" / "support" / "component-index.html").exists()

    def test_does_not_overwrite(self, tmp_path: Path) -> None:
        scaffold_support_files(str(tmp_path), "e2e", "js")
        created = scaffold_support_files(str(tmp_path), "e2e", "js")
        assert len(created) == 0  # Nothing new created
