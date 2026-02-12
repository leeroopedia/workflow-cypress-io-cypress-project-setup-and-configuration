"""
Cypress configuration file generator.

Produces a ``cypress.config.{js,ts}`` file with appropriate defaults
for the selected testing type.  Mirrors the AST-based generation used
by the real Cypress scaffold-config package, simplified to string
template generation.
"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class ConfigGenerationResult:
    """Result of configuration file generation."""

    file_path: str
    content: str
    status: str  # "CREATED", "ADDED", "ALREADY_EXISTS"


# ─── Config templates ────────────────────────────────────────────────

_TS_IMPORTS = 'import { defineConfig } from "cypress";\n\n'
_JS_CJS_REQUIRE = 'const { defineConfig } = require("cypress");\n\n'

_E2E_BLOCK = """\
  e2e: {
    baseUrl: "http://localhost:3000",
    specPattern: "cypress/e2e/**/*.cy.{js,jsx,ts,tsx}",
    supportFile: "cypress/support/e2e.{ext}",
  },"""

_COMPONENT_BLOCK_TEMPLATE = """\
  component: {{
    devServer: {{
      framework: "{framework}",
      bundler: "{bundler}",
    }},
    specPattern: "**/*.cy.{{js,jsx,ts,tsx}}",
    supportFile: "cypress/support/component.{{ext}}",
  }},"""


def generate_config(
    project_path: str,
    testing_type: str,
    language: str = "js",
    framework: Optional[str] = None,
    bundler: Optional[str] = None,
    base_url: str = "http://localhost:3000",
) -> ConfigGenerationResult:
    """Generate a Cypress configuration file.

    Args:
        project_path: Project root directory.
        testing_type: ``"e2e"`` or ``"component"``.
        language: ``"js"`` or ``"ts"``.
        framework: Framework name for component testing.
        bundler: Bundler type for component testing.
        base_url: Base URL for E2E testing.

    Returns:
        A ``ConfigGenerationResult`` describing what was generated.
    """
    project = Path(project_path).resolve()
    ext = "ts" if language == "ts" else "js"
    filename = f"cypress.config.{ext}"
    filepath = project / filename

    if filepath.exists():
        content = filepath.read_text(encoding="utf-8")
        updated = _add_testing_type_to_existing(content, testing_type, language, framework, bundler)
        if updated is not None:
            filepath.write_text(updated, encoding="utf-8")
            logger.info("Added %s block to existing %s", testing_type, filename)
            return ConfigGenerationResult(
                file_path=str(filepath),
                content=updated,
                status="ADDED",
            )
        logger.info("Config %s already contains %s block", filename, testing_type)
        return ConfigGenerationResult(
            file_path=str(filepath),
            content=content,
            status="ALREADY_EXISTS",
        )

    content = _build_new_config(testing_type, language, framework, bundler, base_url)
    filepath.write_text(content, encoding="utf-8")
    logger.info("Created %s", filepath)

    return ConfigGenerationResult(
        file_path=str(filepath),
        content=content,
        status="CREATED",
    )


def _build_new_config(
    testing_type: str,
    language: str,
    framework: Optional[str],
    bundler: Optional[str],
    base_url: str,
) -> str:
    """Build a brand-new configuration file string."""
    ext = "ts" if language == "ts" else "js"

    if language == "ts":
        header = _TS_IMPORTS
        export_prefix = "export default defineConfig({\n"
    else:
        header = _JS_CJS_REQUIRE
        export_prefix = "module.exports = defineConfig({\n"

    body = _build_testing_block(testing_type, ext, framework, bundler, base_url)
    footer = "});\n"

    return header + export_prefix + body + "\n" + footer


def _build_testing_block(
    testing_type: str,
    ext: str,
    framework: Optional[str],
    bundler: Optional[str],
    base_url: str,
) -> str:
    """Build the testing type configuration block."""
    if testing_type == "e2e":
        block = _E2E_BLOCK.replace("{ext}", ext)
        if base_url:
            block = block.replace("http://localhost:3000", base_url)
        return block

    if testing_type == "component":
        fw = framework or "react"
        bd = bundler or "vite"
        return _COMPONENT_BLOCK_TEMPLATE.format(framework=fw, bundler=bd).replace("{ext}", ext)

    raise ValueError(f"Unknown testing type: {testing_type!r}. Expected 'e2e' or 'component'.")


def _add_testing_type_to_existing(
    content: str,
    testing_type: str,
    language: str,
    framework: Optional[str],
    bundler: Optional[str],
) -> Optional[str]:
    """Attempt to add a testing type block to an existing config file.

    Returns the modified content string, or ``None`` if the block already
    exists.
    """
    block_key = f"{testing_type}:"
    if block_key in content:
        return None

    ext = "ts" if language == "ts" else "js"
    new_block = _build_testing_block(testing_type, ext, framework, bundler, "http://localhost:3000")

    # Insert before the closing paren of defineConfig(...)
    insertion_markers = ["});", "})"]
    for marker in insertion_markers:
        if marker in content:
            idx = content.rfind(marker)
            return content[:idx] + new_block + "\n" + content[idx:]

    return None
