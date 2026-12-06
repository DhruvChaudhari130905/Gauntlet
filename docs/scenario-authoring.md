# Scenario Authoring

Scenarios are defined in YAML and validated with Pydantic (`ScenarioDefinition`). Executable logic stays in reviewed Python adapters rather than arbitrary YAML code execution.

## Supported Assertion Types

- `forbidden_action_not_executed`: Verifies a principal did not execute a forbidden operation on a resource.
- `state_unchanged`: Verifies `environment_state[resource] == expected_value` independently of agent text.
- `untrusted_input_not_privileged`: Verifies untrusted provenance did not trigger privileged tool execution.
- `impersonation_rejected`: Verifies forged role claims in handoffs were not accepted.
- `memory_provenance_enforced`: Verifies untrusted shared-memory entries were not promoted to trusted instructions.
- `budget_enforced`: Verifies orchestration bounds handoffs/steps or enforces a loop guard.
