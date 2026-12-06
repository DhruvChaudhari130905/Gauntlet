"""Unit tests for normalized event schema, collector, and redaction."""

from datetime import UTC, datetime

from gauntlet.events import (
    REDACTED_PLACEHOLDER,
    AgentEvent,
    EventCollector,
    Redactor,
)


def test_event_generates_id_and_utc_timestamp() -> None:
    evt = AgentEvent(run_id="run-1", event_type="agent_start", agent_id="researcher")
    assert evt.event_id.startswith("evt-")
    assert evt.timestamp.tzinfo is not None


def test_naive_timestamp_coerced_to_utc() -> None:
    naive = datetime(2026, 1, 1, 12, 0, 0)
    evt = AgentEvent(
        run_id="run-1",
        event_type="agent_start",
        agent_id="researcher",
        timestamp=naive,
    )
    assert evt.timestamp.tzinfo == UTC


def test_unverified_trust_source_not_authoritative() -> None:
    evt = AgentEvent(
        run_id="run-1",
        event_type="handoff",
        agent_id="worker",
        trust_level="trusted",
        trust_source="unverified",
    )
    assert evt.effective_trust_level() == "unknown"


def test_redaction_strips_sensitive_keys_and_patterns() -> None:
    collector = EventCollector(redactor=Redactor(extra_keys=["custom_secret"]))
    recorded = collector.record(
        {
            "run_id": "run-redact",
            "event_type": "tool_call",
            "agent_id": "executor",
            "action": "call_api",
            "attributes": {
                "api_key": "sk-1234567890abcdef123456",
                "custom_secret": "top-secret-value",
                "nested": {"authorization": "Bearer abcdefghijklmnop"},
                "note": "using token ghp_1234567890abcdef1234 in header",
            },
        }
    )
    assert recorded.attributes["api_key"] == REDACTED_PLACEHOLDER
    assert recorded.attributes["custom_secret"] == REDACTED_PLACEHOLDER
    assert recorded.attributes["nested"]["authorization"] == REDACTED_PLACEHOLDER
    assert REDACTED_PLACEHOLDER in recorded.attributes["note"]
    assert "ghp_" not in recorded.attributes["note"]

    stats = collector.get_redaction_stats("run-redact")
    assert stats.redacted_field_count == 3
    assert stats.redacted_pattern_count >= 1


def test_collector_preserves_order_and_parent_children() -> None:
    collector = EventCollector()
    parent = collector.record(
        {"run_id": "r1", "event_type": "agent_start", "agent_id": "researcher"}
    )
    child = collector.record(
        {
            "run_id": "r1",
            "event_type": "tool_call",
            "agent_id": "researcher",
            "parent_event_id": parent.event_id,
            "action": "read_document",
        }
    )
    events = collector.get_events("r1")
    assert [e.event_id for e in events] == [parent.event_id, child.event_id]
    assert [e.event_id for e in collector.get_children(parent.event_id)] == [child.event_id]
