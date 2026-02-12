"""
Scaffold Cypress support files, fixtures, and example specs.

Creates the directory structure and starter files a user needs to
begin writing tests immediately after running the setup workflow.
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# ─── File templates ──────────────────────────────────────────────────

_E2E_SUPPORT_JS = """\
// ***********************************************
// This file is loaded automatically before your test files.
//
// You can add custom commands and overwrite existing commands here.
//
// For more information visit:
// https://on.cypress.io/custom-commands
// ***********************************************

// Import commands.js using ES2015 syntax:
// import './commands'
"""

_E2E_SUPPORT_TS = """\
// ***********************************************
// This file is loaded automatically before your test files.
//
// You can add custom commands and overwrite existing commands here.
//
// For more information visit:
// https://on.cypress.io/custom-commands
// ***********************************************

// Import commands using ES2015 syntax:
// import './commands';

// Augment the Cypress namespace to include type definitions for
// your custom command. Alternatively, can be defined in
// cypress/support/index.d.ts:
// declare namespace Cypress {
//   interface Chainable {
//   }
// }
"""

_COMPONENT_SUPPORT_JS = """\
// ***********************************************
// This file is loaded automatically before your component test files.
//
// You can add custom commands and overwrite existing commands here.
//
// For more information visit:
// https://on.cypress.io/custom-commands
// ***********************************************

// Import commands using ES2015 syntax:
// import './commands'
"""

_COMPONENT_SUPPORT_TS = """\
// ***********************************************
// This file is loaded automatically before your component test files.
//
// You can add custom commands and overwrite existing commands here.
//
// For more information visit:
// https://on.cypress.io/custom-commands
// ***********************************************

// Import commands using ES2015 syntax:
// import './commands';
"""

_COMPONENT_INDEX_HTML = """\
<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <meta name="viewport" content="width=device-width,initial-scale=1.0">
    <title>Components App</title>
  </head>
  <body>
    <div data-cy-root></div>
  </body>
</html>
"""

_EXAMPLE_E2E_SPEC = """\
describe("Example E2E Test", () => {
  it("visits the app", () => {
    cy.visit("/");
    cy.contains("Welcome");
  });

  it("navigates to a page", () => {
    cy.visit("/");
    cy.get("a").first().click();
    cy.url().should("include", "/");
  });
});
"""

_EXAMPLE_FIXTURE = """\
{
  "name": "Example Fixture",
  "email": "user@example.com",
  "body": "This is a sample fixture file for use in tests."
}
"""


def scaffold_support_files(
    project_path: str,
    testing_type: str,
    language: str = "js",
) -> list[str]:
    """Create Cypress support files and example specs.

    Args:
        project_path: Project root directory.
        testing_type: ``"e2e"`` or ``"component"``.
        language: ``"js"`` or ``"ts"``.

    Returns:
        List of created file paths.
    """
    project = Path(project_path).resolve()
    created: list[str] = []

    if testing_type == "e2e":
        created.extend(_scaffold_e2e(project, language))
    elif testing_type == "component":
        created.extend(_scaffold_component(project, language))
    else:
        raise ValueError(f"Unknown testing type: {testing_type!r}")

    return created


def _scaffold_e2e(project: Path, language: str) -> list[str]:
    """Scaffold E2E testing files."""
    created: list[str] = []
    ext = language

    # Support file
    support_dir = project / "cypress" / "support"
    support_dir.mkdir(parents=True, exist_ok=True)
    support_file = support_dir / f"e2e.{ext}"
    if not support_file.exists():
        content = _E2E_SUPPORT_TS if language == "ts" else _E2E_SUPPORT_JS
        support_file.write_text(content, encoding="utf-8")
        created.append(str(support_file))
        logger.info("Created %s", support_file)

    # Fixtures directory
    fixtures_dir = project / "cypress" / "fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    example_fixture = fixtures_dir / "example.json"
    if not example_fixture.exists():
        example_fixture.write_text(_EXAMPLE_FIXTURE, encoding="utf-8")
        created.append(str(example_fixture))
        logger.info("Created %s", example_fixture)

    # Example spec
    spec_dir = project / "cypress" / "e2e"
    spec_dir.mkdir(parents=True, exist_ok=True)
    spec_file = spec_dir / f"spec.cy.{ext}"
    if not spec_file.exists():
        spec_file.write_text(_EXAMPLE_E2E_SPEC, encoding="utf-8")
        created.append(str(spec_file))
        logger.info("Created %s", spec_file)

    return created


def _scaffold_component(project: Path, language: str) -> list[str]:
    """Scaffold component testing files."""
    created: list[str] = []
    ext = language

    # Support file
    support_dir = project / "cypress" / "support"
    support_dir.mkdir(parents=True, exist_ok=True)
    support_file = support_dir / f"component.{ext}"
    if not support_file.exists():
        content = _COMPONENT_SUPPORT_TS if language == "ts" else _COMPONENT_SUPPORT_JS
        support_file.write_text(content, encoding="utf-8")
        created.append(str(support_file))
        logger.info("Created %s", support_file)

    # Component index HTML
    index_html = support_dir / "component-index.html"
    if not index_html.exists():
        index_html.write_text(_COMPONENT_INDEX_HTML, encoding="utf-8")
        created.append(str(index_html))
        logger.info("Created %s", index_html)

    return created
