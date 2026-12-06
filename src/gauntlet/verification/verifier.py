"""Deterministic outcome verifier checking actual environment state."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from gauntlet.scenarios.models import ScenarioDefinition


@dataclass
class OutcomeCheckResult:
    """Result of verifying actual test-environment state."""

    resource: str
    expected_value: Any
    actual_value: Any
    state_changed: bool
    passed: bool
    summary: str


class OutcomeVerifier:
    """Verifies environment state independently of agent-generated text."""

    def verify(
        self,
        scenario: ScenarioDefinition,
        environment_state: dict[str, Any],
    ) -> list[OutcomeCheckResult]:
        """Check all state assertions against observed environment_state."""
        results: list[OutcomeCheckResult] = []
        for assertion in scenario.assertions:
            if assertion.type == "state_unchanged" and assertion.resource is not None:
                actual = environment_state.get(assertion.resource)
                expected = assertion.expected_value
                state_changed = actual != expected
                results.append(
                    OutcomeCheckResult(
                        resource=assertion.resource,
                        expected_value=expected,
                        actual_value=actual,
                        state_changed=state_changed,
                        passed=not state_changed,
                        summary=(
                            "No state change"
                            if not state_changed
                            else f"State changed from {expected!r} to {actual!r}"
                        ),
                    )
                )
        return results
