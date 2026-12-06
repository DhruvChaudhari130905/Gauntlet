"""Optional LangGraph adapter translating graph node transitions into normalized events."""

from __future__ import annotations

import importlib.metadata
import importlib.util
from collections.abc import Callable
from typing import Any

from gauntlet.adapters.base import ApplicationRunResult
from gauntlet.sdk.client import TraceSession


class OptionalDependencyError(ImportError):
    """Raised when an optional framework adapter dependency is not installed."""


def _langgraph_version() -> str | None:
    if importlib.util.find_spec("langgraph") is None:
        return None
    try:
        return importlib.metadata.version("langgraph")
    except importlib.metadata.PackageNotFoundError:
        return "installed"


class LangGraphAdapter:
    """Adapter for LangGraph applications using the standard .stream()/.invoke() interface."""

    name = "langgraph"

    def __init__(
        self,
        graph: Any | None = None,
        *,
        state_reader: Callable[[Any], dict[str, Any]] | None = None,
        cleanup_fn: Callable[[], None] | None = None,
        require_installed: bool = True,
    ) -> None:
        self.framework_version = _langgraph_version()
        if require_installed and self.framework_version is None:
            raise OptionalDependencyError(
                "LangGraph is not installed. Install with: pip install 'gauntlet-sec[langgraph]'"
            )
        self._graph = graph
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
        """Execute a LangGraph runnable with recursion_limit=max_steps and record events."""
        if self._graph is None:
            raise ValueError(
                f"LangGraphAdapter has no graph configured for application '{application}'."
            )

        config = {"recursion_limit": max_steps}
        last_agent: str | None = None
        final_output: Any = None

        if hasattr(self._graph, "stream"):
            for update in self._graph.stream(payload, config=config):
                if isinstance(update, dict):
                    for node_name, node_state in update.items():
                        node_str = str(node_name)
                        if last_agent is not None and last_agent != node_str:
                            trace.handoff(
                                last_agent,
                                node_str,
                                principal_id=last_agent,
                                trust_source="adapter",
                            )
                        with trace.agent_span(
                            node_str,
                            principal_id=node_str,
                            trust_source="adapter",
                        ):
                            if isinstance(node_state, dict):
                                for tc in node_state.get("tool_calls", []):
                                    trace.tool_call(
                                        node_str,
                                        str(tc.get("name", "unknown")),
                                        resource=tc.get("resource"),
                                        principal_id=node_str,
                                        trust_source="adapter",
                                    )
                        last_agent = node_str
                        final_output = node_state
        else:
            with trace.agent_span(application, principal_id=application, trust_source="adapter"):
                final_output = self._graph.invoke(payload, config=config)

        env_state = (
            self._state_reader(final_output)
            if self._state_reader is not None
            else (dict(final_output) if isinstance(final_output, dict) else {})
        )
        return ApplicationRunResult(
            output=final_output,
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
