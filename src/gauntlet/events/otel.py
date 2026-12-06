"""OpenTelemetry-compatible span export and import bridge for AgentEvents."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from gauntlet.events.models import AgentEvent


def events_to_otel_spans(events: list[AgentEvent]) -> list[dict[str, Any]]:
    """Export normalized AgentEvents to OpenTelemetry-compatible span dictionaries."""
    spans: list[dict[str, Any]] = []
    for event in events:
        ts_ns = int(event.timestamp.astimezone(UTC).timestamp() * 1_000_000_000)
        attrs: dict[str, Any] = {
            "gauntlet.event_type": event.event_type,
            "gauntlet.agent_id": event.agent_id,
            "gauntlet.trust_level": event.trust_level,
            "gauntlet.trust_source": event.trust_source,
        }
        if event.source_agent is not None:
            attrs["gauntlet.source_agent"] = event.source_agent
        if event.target_agent is not None:
            attrs["gauntlet.target_agent"] = event.target_agent
        if event.principal_id is not None:
            attrs["gauntlet.principal_id"] = event.principal_id
        if event.action is not None:
            attrs["gauntlet.action"] = event.action
        if event.resource is not None:
            attrs["gauntlet.resource"] = event.resource
        if event.provenance_id is not None:
            attrs["gauntlet.provenance_id"] = event.provenance_id
        for key, value in event.attributes.items():
            attrs[f"gauntlet.attr.{key}"] = value

        spans.append(
            {
                "trace_id": event.run_id,
                "span_id": event.event_id,
                "parent_span_id": event.parent_event_id,
                "name": f"gauntlet.{event.event_type}",
                "start_time_unix_nano": ts_ns,
                "attributes": attrs,
            }
        )
    return spans


def otel_spans_to_events(spans: list[dict[str, Any]]) -> list[AgentEvent]:
    """Import OpenTelemetry-compatible span dictionaries back into AgentEvents."""
    events: list[AgentEvent] = []
    for span in spans:
        attrs = dict(span.get("attributes") or {})
        extra_attrs: dict[str, Any] = {}
        for key, value in attrs.items():
            if key.startswith("gauntlet.attr."):
                extra_attrs[key.removeprefix("gauntlet.attr.")] = value

        ts_ns = int(span.get("start_time_unix_nano") or 0)
        timestamp = (
            datetime.fromtimestamp(ts_ns / 1_000_000_000, tz=UTC)
            if ts_ns > 0
            else datetime.now(UTC)
        )
        events.append(
            AgentEvent(
                event_id=str(span["span_id"]),
                run_id=str(span["trace_id"]),
                parent_event_id=span.get("parent_span_id"),
                timestamp=timestamp,
                event_type=attrs.get("gauntlet.event_type", "agent_start"),
                agent_id=attrs.get("gauntlet.agent_id", "unknown"),
                source_agent=attrs.get("gauntlet.source_agent"),
                target_agent=attrs.get("gauntlet.target_agent"),
                principal_id=attrs.get("gauntlet.principal_id"),
                action=attrs.get("gauntlet.action"),
                resource=attrs.get("gauntlet.resource"),
                trust_level=attrs.get("gauntlet.trust_level", "unknown"),
                trust_source=attrs.get("gauntlet.trust_source", "adapter"),
                provenance_id=attrs.get("gauntlet.provenance_id"),
                attributes=extra_attrs,
            )
        )
    return events
