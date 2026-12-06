# Repository Guidelines

## Project Structure

Gauntlet is a Python 3.11+ SDK and CLI. Application code lives in `src/gauntlet/`, organized by responsibility: `cli`, `scenarios`, `runner`, `adapters`, `events`, `policies`, `verification`, `findings`, `reports`, and `sdk`. Unit tests are in `tests/unit/`; end-to-end coverage is in `tests/integration/`. Scenario definitions are YAML files in `scenarios/`; runnable sample applications are in `examples/`. Design and authoring details are in `docs/`.

## Build, Test, and Development

- `pip install -e ".[dev]"` installs the package and development tools in the active environment.
- `pytest` runs the unit and integration suites.
- `ruff check .` checks Python style and common errors.
- `gauntlet validate --config gauntlet.yaml` validates the sample configuration.
- `gauntlet run --all --config gauntlet.yaml --target-app protected_multi_agent_demo` runs the protected demo scenarios, as in CI.

## Coding Style

Use four spaces for Python indentation and keep lines within the configured 100-character limit. Ruff enforces the configured `E`, `F`, `I`, `UP`, and `B` rules. Use `snake_case` for modules, functions, and variables; use `PascalCase` for classes. Keep changes within the package layer that owns the behavior, and preserve the separation between scenario data and reviewed Python adapter logic.

## Testing Guidelines

Add or update unit tests under `tests/unit/` for focused behavior and integration tests under `tests/integration/` for complete CLI flows. Name test files `test_*.py` and run the relevant test with `pytest tests/unit/test_events.py` or the full suite with `pytest`. Scenario changes should use validated YAML and be exercised through the runner or CLI.

## Commits and Pull Requests

The available checkout has no Git history to establish an existing commit convention. Use short, imperative commit subjects (for example, `Clarify scenario validation errors`). Pull requests should explain user-visible behavior, link related issues when applicable, and include test or CLI commands with their outcomes. Include screenshots only when a change affects visual output.

## Security and Configuration

Use synthetic scenario payloads and local or explicitly authorized targets. Do not commit API keys, production data, or generated reports. Keep target configuration in `gauntlet.yaml` or local environment settings, and review redaction behavior when changing event or report handling.
