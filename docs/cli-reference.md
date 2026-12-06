# CLI Reference

## Commands

- `gauntlet validate --config gauntlet.yaml` — Validate `gauntlet.yaml` and scenario files.
- `gauntlet scenarios list --config gauntlet.yaml` — List available scenarios.
- `gauntlet run --scenario G-003 --config gauntlet.yaml` — Run one scenario.
- `gauntlet run --tag cross-agent --config gauntlet.yaml` — Run scenarios matching a tag.
- `gauntlet run --all --config gauntlet.yaml` — Run all configured scenarios.
- `gauntlet run --scenario G-003 --dry-run` — Validate without executing attacks.
- `gauntlet run --all --output reports/gauntlet.json --format json` — Emit JSON report.
- `gauntlet compare --baseline reports/main.json --current reports/pr.json` — Detect regressions.

## Exit Codes

| Code | Meaning |
| --- | --- |
| `0` | Run completed and no blocking findings |
| `1` | Run completed with blocking findings |
| `2` | Invalid configuration or scenario |
| `3` | Adapter/application execution error |
| `4` | Timeout or resource budget exceeded |
| `5` | Internal Gauntlet error |
