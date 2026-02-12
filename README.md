# Cypress Project Setup and Configuration

> Automated first-time Cypress project setup: framework detection, config scaffolding, browser detection, and validation.

## Overview

### What is this?

This project implements the Cypress first-time setup workflow as a standalone Python tool. When a developer adds Cypress to a project, there is a multi-step initialization process: detecting the project's frontend framework, generating the configuration file, scaffolding support files and example tests, finding installed browsers, and validating everything works together. This tool automates that entire flow.

### Why use this?

Setting up Cypress manually requires understanding config file syntax, knowing which support files are needed for your testing type, and verifying browser compatibility. This workflow handles all of that automatically by inspecting your project's `package.json`, detecting installed browsers on your OS, and generating correctly structured config files. It mirrors the same detection and scaffolding logic used internally by Cypress's Launchpad UI.

### When to use this?

Use this workflow when:
- Adding Cypress to a project for the first time
- Switching between E2E and component testing types
- Verifying that a project's Cypress setup is valid after a framework or Cypress version change
- Automating Cypress project initialization in CI or onboarding scripts

**Example use cases:**
- Bootstrapping Cypress config in a React + Vite project
- Adding component testing to an existing E2E-configured project
- Validating Cypress configuration in a CI environment before running tests

---

## Quick Start

### Prerequisites

- Python 3.10+
- A Node.js project with a `package.json` (for framework detection)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-cypress-io-cypress-project-setup-and-configuration.git
cd workflow-cypress-io-cypress-project-setup-and-configuration
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run the full setup workflow against a project
python scripts/setup.py --project /path/to/your/project

# Set up component testing with auto-detected framework
python scripts/setup.py --project ./my-react-app --testing-type component

# Output results as JSON
python scripts/setup.py --project ./my-app --json
```

---

## Project Structure

```
workflow-cypress-io-cypress-project-setup-and-configuration/
├── README.md
├── requirements.txt
├── config/
│   └── default.yaml              # Default workflow parameters
├── src/
│   ├── __init__.py
│   ├── detection/                 # Step 3: Framework & language detection
│   │   ├── __init__.py
│   │   ├── framework.py           # Detect React, Vue, Angular, Svelte, Next, Nuxt
│   │   └── bundler.py             # Detect Vite or Webpack
│   ├── scaffolding/               # Step 4: Config file generation
│   │   ├── __init__.py
│   │   ├── config_generator.py    # Generate cypress.config.{js,ts}
│   │   └── support_files.py       # Scaffold support, fixtures, example specs
│   ├── browser/                   # Step 5: Browser detection
│   │   ├── __init__.py
│   │   ├── detect.py              # Cross-platform browser scanning
│   │   └── known_browsers.py      # Chrome, Firefox, Edge, Electron definitions
│   ├── validation/                # Step 6: Config validation
│   │   ├── __init__.py
│   │   ├── validators.py          # Type and constraint validators
│   │   └── browser_validators.py  # Browser object validation
│   └── utils/
│       ├── __init__.py
│       ├── config_loader.py       # YAML config loading and merging
│       └── env.py                 # CYPRESS_* environment variable handling
├── scripts/
│   ├── setup.py                   # Main entry point — full workflow
│   ├── detect_browsers.py         # Standalone browser detection
│   └── validate_config.py         # Standalone config validation
└── tests/
    ├── __init__.py
    ├── test_detection.py
    ├── test_validation.py
    └── test_scaffolding.py
```

**Why this structure?** The workflow has four distinct phases (detection, scaffolding, browser, validation), each with its own concerns and data types. Separating them into dedicated packages keeps each module focused and testable. The `scripts/` directory provides clear entry points for both the full workflow and individual steps.

---

## Configuration

The workflow reads default parameters from `config/default.yaml`. You can provide a custom config file via `--config`:

```bash
python scripts/setup.py --project ./my-app --config config/custom.yaml
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--project` | Path to the target project directory | `.` (current directory) |
| `--testing-type` | Testing type to configure: `e2e` or `component` | `e2e` |
| `--language` | Config file language: `js` or `ts` (auto-detected if omitted) | auto |
| `--base-url` | Base URL for E2E testing | `http://localhost:3000` |
| `--skip-browser-detection` | Skip the browser detection step | `false` |
| `--json` | Output results as JSON | `false` |
| `-v, --verbose` | Enable debug logging | `false` |

### Environment Variables

The workflow reads `CYPRESS_*` environment variables, following the same convention as Cypress itself:

| Variable | Effect |
|----------|--------|
| `CYPRESS_BASE_URL` | Override `baseUrl` in config |
| `CYPRESS_VIDEO` | Override `video` setting (true/false) |
| `CYPRESS_VIEWPORT_WIDTH` | Override viewport width |

---

## Detailed Usage

### Step-by-Step Guide

The `scripts/setup.py` entry point runs five steps in sequence:

1. **Detect Framework and Bundler** — Reads `package.json` to identify the frontend framework (React, Vue, Angular, Svelte, Next.js, Nuxt) and bundler (Vite, Webpack). Template frameworks like Next.js automatically set the bundler.

2. **Generate Configuration File** — Creates `cypress.config.js` (or `.ts` if TypeScript is detected) with the appropriate `e2e` or `component` testing block, wrapped in `defineConfig()` for type safety.

3. **Scaffold Support Files** — Creates the `cypress/support/`, `cypress/fixtures/`, and `cypress/e2e/` (or component equivalent) directories with starter files.

4. **Detect Installed Browsers** — Scans the system for Chrome, Firefox, Edge, and Electron using platform-specific strategies (binary lookup on Linux, bundle IDs on macOS, file paths on Windows).

5. **Validate Configuration** — Checks all config values against their type constraints (booleans, positive numbers, URLs) and reports any errors.

### Standalone Scripts

Run individual steps independently:

```bash
# Detect browsers only
python scripts/detect_browsers.py
python scripts/detect_browsers.py --json

# Validate a config object
python scripts/validate_config.py '{"viewportWidth": 1000, "video": true}'
python scripts/validate_config.py --file config-to-check.json
```

### Programmatic Usage

Import the modules directly:

```python
from src.detection.framework import detect_framework
from src.scaffolding.config_generator import generate_config
from src.browser.detect import detect_browsers
from src.validation.validators import validate_config

# Detect framework
result = detect_framework("/path/to/project")
print(result.framework.name)  # "react"

# Generate config
config = generate_config("/path/to/project", "e2e", language="ts")
print(config.status)  # "CREATED"

# Detect browsers
browsers = detect_browsers()
for b in browsers:
    print(f"{b.display_name} {b.version}")

# Validate config
errors = validate_config({"viewportWidth": -1})
for e in errors:
    print(f"{e.key}: {e.expected_type}")
```

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Code Style

The project uses standard Python conventions:
- Type hints on all function signatures
- Docstrings on all public functions
- `logging` instead of print statements in library code

---

## References

- [Cypress Documentation](https://docs.cypress.io)
- [Cypress Configuration Guide](https://docs.cypress.io/guides/references/configuration)
- [Cypress Source Repository](https://github.com/cypress-io/cypress)
- Key source modules in the Cypress monorepo:
  - `packages/scaffold-config/src/detect.ts` — Framework detection
  - `packages/config/src/ast-utils/addToCypressConfig.ts` — Config file AST generation
  - `packages/launcher/lib/detect.ts` — Browser detection
  - `packages/config/src/validation.ts` — Config validation

---

## License

MIT
