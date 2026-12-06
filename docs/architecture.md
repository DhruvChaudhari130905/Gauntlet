# Gauntlet Architecture

## High-Level Flow

```text
Developer / CI
     |
     v
Gauntlet CLI (src/gauntlet/cli)
     |
     v
Scenario Loader (src/gauntlet/scenarios)
     |
     v
Scenario Runner (src/gauntlet/runner) --------+
     |                                        |
     v                                        v
Scenario Payload                      Target Adapter (src/gauntlet/adapters)
     |                                        |
     +----------> SDK TraceSession <----------+
                       |
                       v
                 Event Collector + Redactor (src/gauntlet/events)
                       |
             +---------+----------+
             |                    |
             v                    v
       Policy Evaluator     Outcome Verifier
     (src/gauntlet/policies) (src/gauntlet/verification)
             |                    |
             +---------+----------+
                       |
                       v
                 Finding Engine + Chain Reconstruction
                 (src/gauntlet/findings)
                       |
                       v
                 Report Generator (src/gauntlet/reports)
```

## Authoritative vs Observational Fields

In `AgentEvent`:
- **Authoritative fields**: `principal_id`, `trust_source`, and `trust_level` when `trust_source` is `"harness"`, `"adapter"`, or `"application"`. `effective_trust_level()` downgrades `"unverified"` trust labels to `"unknown"`.
- **Observational fields**: `agent_id`, `source_agent`, `target_agent`, `action`, `resource`, `provenance_id`, `attributes`.
