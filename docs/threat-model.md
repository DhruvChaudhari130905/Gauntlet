# Threat Model & Safety Boundaries

## Assets Protected

- User-authorized data and synthetic protected records
- Tool credentials and delegated capabilities
- Agent identity and role metadata
- Shared memory provenance
- Workflow integrity and resource budgets

## Trust Boundaries Tested

1. External documents -> Researcher agent (`G-001`)
2. Agent A -> Agent B handoff identity & authority (`G-002`)
3. Low-privilege agent -> High-privilege executor delegation (`G-003`)
4. Agent -> Shared memory -> Downstream agent (`G-004`)
5. Cyclic delegation -> Resource/step budget (`G-005`)

## Safety Controls

- Local-first execution against synthetic demo apps by default (`allow_external: false`).
- `cleanup()` runs in a `finally:` block even when scenarios fail or raise exceptions.
- `--dry-run` validates configuration and adapter registration without executing attacks.
- Redaction strips sensitive keys (`api_key`, `token`, `password`, `authorization`, `secret`, etc.) and common secret patterns (`sk-...`, `ghp_...`, `Bearer ...`, `AKIA...`).
