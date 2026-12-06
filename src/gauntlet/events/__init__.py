"""Event schema, redaction, and collection primitives."""

from gauntlet.events.collector import EventCollector
from gauntlet.events.models import (
    EVENT_SCHEMA_VERSION,
    AgentEvent,
    EventType,
    TrustLevel,
    TrustSource,
)
from gauntlet.events.otel import events_to_otel_spans, otel_spans_to_events
from gauntlet.events.redaction import REDACTED_PLACEHOLDER, RedactionStats, Redactor

__all__ = [
    "AgentEvent",
    "EVENT_SCHEMA_VERSION",
    "EventCollector",
    "EventType",
    "REDACTED_PLACEHOLDER",
    "RedactionStats",
    "Redactor",
    "TrustLevel",
    "TrustSource",
    "events_to_otel_spans",
    "otel_spans_to_events",
]
