# Gauntlet

**Cross-agent security testing SDK and CLI for multi-agent AI applications.**

Gauntlet tests whether malicious instructions, forged authority, delegated permissions, poisoned shared memory, or delegation loops can cross trust boundaries in multi-agent workflows—and produces evidence-backed findings for local runs and CI.

> **Scope & Limitations:** A passing Gauntlet run means only that the configured scenarios passed under the recorded conditions. It does **not** prove that an agent system is secure, nor does it claim formal compliance with OWASP, NIST, or any external standard.

## Quickstart

### 1. Install in a clean Python 3.11+ environment

```bash
pip install -e ".[dev]"
```

Or with `uv`:

```bash
uv venv --python 3.13
uv pip install -e ".[dev]"
```

### 2. Validate configuration and list scenarios

```bash
gauntlet validate --config gauntlet.yaml
gauntlet scenarios list --config gauntlet.yaml
```

### 3. Run the included vulnerable demo

```bash
gauntlet run --all --config gauntlet.yaml --output reports/vulnerable.json
```

Expected: exits with code `1` and reports confirmed security findings (`G-001`..`G-004`) plus a separate reliability finding (`G-005`).

### 4. Run the protected demo

```bash
gauntlet run --all --config gauntlet.yaml --target-app protected_multi_agent_demo --output reports/protected.json
```

Expected: exits with code `0` with all configured assertions passing.

### 5. Compare reports

```bash
gauntlet compare --baseline reports/protected.json --current reports/vulnerable.json
```

## Safe Use

- Run Gauntlet only against local test environments or explicitly authorized target applications.
- Keep scenario payloads synthetic; never commit raw API keys or production data.
- Built-in redaction strips common credential keys and token patterns before storing or serializing reports.

## Documentation

- [Architecture](docs/architecture.md)
- [Threat Model](docs/threat-model.md)
- [Scenario Authoring](docs/scenario-authoring.md)
- [CLI Reference](docs/cli-reference.md)
