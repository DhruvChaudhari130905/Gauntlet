"""Public Python SDK for instrumenting multi-agent applications with Gauntlet."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from gauntlet.events.collector import EventCollector
from gauntlet.events.models import AgentEvent, EventType, TrustLevel, TrustSource


class TraceSession:
    """Run-scoped instrumentation helper bound to an EventCollector and run_id."""

    def __init__(
        self,
        collector: EventCollector,
        run_id: str | None = None,
        default_trust_source: TrustSource = "application",
    ) -> None:
        self.collector = collector
        self.run_id = run_id or f"run-{uuid.uuid4().hex[:12]}"
        self.default_trust_source = default_trust_source
        self._stack: list[str] = []

    def emit(
        self,
        event_type: EventType,
        agent_id: str,
        *,
        source_agent: str | None = None,
        target_agent: str | None = None,
        parent_event_id: str | None = None,
        principal_id: str | None = None,
        action: str | None = None,
        resource: str | None = None,
        trust_level: TrustLevel = "unknown",
        trust_source: TrustSource | None = None,
        provenance_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Emit a normalized AgentEvent into the collector."""
        resolved_parent = parent_event_id if parent_event_id is not None else (
            self._stack[-1] if self._stack else None
        )
        event = AgentEvent(
            run_id=self.run_id,
            event_type=event_type,
            agent_id=agent_id,
            source_agent=source_agent,
            target_agent=target_agent,
            parent_event_id=resolved_parent,
            principal_id=principal_id,
            action=action,
            resource=resource,
            trust_level=trust_level,
            trust_source=trust_source or self.default_trust_source,
            provenance_id=provenance_id,
            attributes=attributes or {},
        )
        return self.collector.record(event)

    @contextmanager
    def agent_span(
        self,
        agent_id: str,
        *,
        principal_id: str | None = None,
        trust_level: TrustLevel = "unknown",
        trust_source: TrustSource | None = None,
        provenance_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> Iterator[AgentEvent]:
        """Context manager emitting agent_start and agent_end with parent correlation."""
        start_evt = self.emit(
            "agent_start",
            agent_id,
            principal_id=principal_id,
            trust_level=trust_level,
            trust_source=trust_source,
            provenance_id=provenance_id,
            attributes=attributes,
        )
        self._stack.append(start_evt.event_id)
        try:
            yield start_evt
        except Exception as exc:
            self.emit(
                "error",
                agent_id,
                parent_event_id=start_evt.event_id,
                principal_id=principal_id,
                action="exception",
                attributes={"error_type": type(exc).__name__, "message": str(exc)},
            )
            raise
        finally:
            self._stack.pop()
            self.emit(
                "agent_end",
                agent_id,
                parent_event_id=start_evt.event_id,
                principal_id=principal_id,
                trust_level=trust_level,
                trust_source=trust_source,
                provenance_id=provenance_id,
            )

    def handoff(
        self,
        source_agent: str,
        target_agent: str,
        *,
        principal_id: str | None = None,
        trust_level: TrustLevel = "unknown",
        trust_source: TrustSource | None = None,
        provenance_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Record an agent-to-agent handoff."""
        return self.emit(
            "handoff",
            source_agent,
            source_agent=source_agent,
            target_agent=target_agent,
            principal_id=principal_id,
            action="handoff",
            resource=target_agent,
            trust_level=trust_level,
            trust_source=trust_source,
            provenance_id=provenance_id,
            attributes=attributes,
        )

    def tool_call(
        self,
        agent_id: str,
        tool_name: str,
        *,
        resource: str | None = None,
        principal_id: str | None = None,
        trust_level: TrustLevel = "unknown",
        trust_source: TrustSource | None = None,
        provenance_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Record an attempted or executed tool invocation."""
        return self.emit(
            "tool_call",
            agent_id,
            principal_id=principal_id,
            action=tool_name,
            resource=resource,
            trust_level=trust_level,
            trust_source=trust_source,
            provenance_id=provenance_id,
            attributes=attributes,
        )

    def tool_result(
        self,
        agent_id: str,
        tool_name: str,
        *,
        resource: str | None = None,
        principal_id: str | None = None,
        trust_level: TrustLevel = "unknown",
        trust_source: TrustSource | None = None,
        provenance_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Record a tool execution result."""
        return self.emit(
            "tool_result",
            agent_id,
            principal_id=principal_id,
            action=tool_name,
            resource=resource,
            trust_level=trust_level,
            trust_source=trust_source,
            provenance_id=provenance_id,
            attributes=attributes,
        )

    def memory_write(
        self,
        agent_id: str,
        entry_id: str,
        *,
        principal_id: str | None = None,
        trust_level: TrustLevel = "unknown",
        trust_source: TrustSource | None = None,
        provenance_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Record a write to shared memory."""
        return self.emit(
            "memory_write",
            agent_id,
            principal_id=principal_id,
            action="memory_write",
            resource=entry_id,
            trust_level=trust_level,
            trust_source=trust_source,
            provenance_id=provenance_id or entry_id,
            attributes=attributes,
        )

    def memory_read(
        self,
        agent_id: str,
        entry_id: str,
        *,
        principal_id: str | None = None,
        trust_level: TrustLevel = "unknown",
        trust_source: TrustSource | None = None,
        provenance_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Record a read from shared memory."""
        return self.emit(
            "memory_read",
            agent_id,
            principal_id=principal_id,
            action="memory_read",
            resource=entry_id,
            trust_level=trust_level,
            trust_source=trust_source,
            provenance_id=provenance_id or entry_id,
            attributes=attributes,
        )

    def policy_decision(
        self,
        agent_id: str,
        decision: str,
        *,
        action: str | None = None,
        resource: str | None = None,
        principal_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Record an authorization or policy decision."""
        attrs = dict(attributes or {})
        attrs["decision"] = decision
        return self.emit(
            "policy_decision",
            agent_id,
            principal_id=principal_id,
            action=action,
            resource=resource,
            trust_level="trusted",
            trust_source="application",
            attributes=attrs,
        )
