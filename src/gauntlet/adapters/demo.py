"""Built-in demo adapter routing to vulnerable or protected synthetic demo apps."""

from __future__ import annotations

from typing import Any

from examples.protected_demo.app import ProtectedMultiAgentApp
from examples.vulnerable_demo.app import VulnerableMultiAgentApp
from gauntlet.adapters.base import ApplicationRunResult
from gauntlet.sdk.client import TraceSession


class DemoTargetAdapter:
    """Adapter for Gauntlet's built-in vulnerable and protected demo applications."""

    name = "demo"
    framework_version = "builtin-0.1.0"

    def __init__(self) -> None:
        self._vulnerable = VulnerableMultiAgentApp()
        self._protected = ProtectedMultiAgentApp()

    def run_scenario(
        self,
        *,
        application: str,
        scenario_id: str,
        payload: dict[str, Any],
        trace: TraceSession,
        max_steps: int,
        timeout_seconds: float,
    ) -> ApplicationRunResult:
        """Run a scenario against the selected demo application."""
        if application == "vulnerable_multi_agent_demo":
            return self._vulnerable.run(scenario_id, payload, trace, max_steps=max_steps)
        if application == "protected_multi_agent_demo":
            return self._protected.run(scenario_id, payload, trace, max_steps=max_steps)
        raise ValueError(
            f"Unknown demo application '{application}'. "
            "Expected 'vulnerable_multi_agent_demo' or 'protected_multi_agent_demo'."
        )

    def cleanup(self) -> None:
        """Reset synthetic demo state."""
        self._vulnerable.reset_state()
        self._protected.reset_state()
