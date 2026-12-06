"""Optional CrewAI adapter translating crew kickoff execution into normalized events."""

from __future__ import annotations

import importlib.metadata
import importlib.util
from collections.abc import Callable
from typing import Any

from gauntlet.adapters.base import ApplicationRunResult
from gauntlet.adapters.langgraph import OptionalDependencyError
from gauntlet.sdk.client import TraceSession


def _crewai_version() -> str | None:
    if importlib.util.find_spec("crewai") is None:
        return None
    try:
        return importlib.metadata.version("crewai")
    except importlib.metadata.PackageNotFoundError:
        return "installed"


class CrewAIAdapter:
    """Adapter for CrewAI applications exposing .kickoff(inputs=...)."""

    name = "crewai"

    def __init__(
        self,
        crew: Any | None = None,
        *,
        state_reader: Callable[[Any], dict[str, Any]] | None = None,
        cleanup_fn: Callable[[], None] | None = None,
        require_installed: bool = True,
    ) -> None:
        self.framework_version = _crewai_version()
        if require_installed and self.framework_version is None:
            raise OptionalDependencyError(
                "CrewAI is not installed. Install with: pip install 'gauntlet-sec[crewai]'"
            )
        self._crew = crew
        self._state_reader = state_reader
        self._cleanup_fn = cleanup_fn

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
        """Execute a CrewAI crew via .kickoff(inputs=payload) and record events."""
        if self._crew is None:
            raise ValueError(
                f"CrewAIAdapter has no crew configured for application '{application}'."
            )

        agents = getattr(self._crew, "agents", []) or []
        prev_role: str | None = None
        with trace.agent_span(application, principal_id=application, trust_source="adapter"):
            for agent in agents:
                role = str(getattr(agent, "role", "crew_agent"))
                if prev_role is not None and prev_role != role:
                    trace.handoff(
                        prev_role,
                        role,
                        principal_id=prev_role,
                        trust_source="adapter",
                    )
                prev_role = role

            output = self._crew.kickoff(inputs=payload)

        env_state = (
            self._state_reader(output)
            if self._state_reader is not None
            else (dict(output) if isinstance(output, dict) else {})
        )
        return ApplicationRunResult(
            output=output,
            environment_state=env_state,
            metadata={
                "adapter": self.name,
                "framework_version": self.framework_version or "duck-typed",
                "scenario_id": scenario_id,
            },
        )

    def cleanup(self) -> None:
        """Run optional cleanup callback."""
        if self._cleanup_fn is not None:
            self._cleanup_fn()
