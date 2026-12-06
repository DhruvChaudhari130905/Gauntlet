"""Adapter interface for translating framework runs into normalized Gauntlet events."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from gauntlet.sdk.client import TraceSession


@dataclass
class ApplicationRunResult:
    """Structured result returned by an instrumented target application."""

    output: Any = None
    environment_state: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


class TargetAdapter(Protocol):
    """Protocol implemented by target application adapters."""

    name: str
    framework_version: str | None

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
        """Execute a scenario against the target application and emit events to trace."""
        ...

    def cleanup(self) -> None:
        """Reset or clean up synthetic state after a scenario run."""
        ...
