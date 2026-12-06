"""In-memory event collector preserving run correlation and parent-child order."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from gauntlet.events.models import AgentEvent
from gauntlet.events.redaction import RedactionStats, Redactor


class EventCollector:
    """Collects, validates, redacts, and queries normalized AgentEvents."""

    def __init__(self, redactor: Redactor | None = None) -> None:
        self._redactor = redactor or Redactor()
        self._events_by_run: dict[str, list[AgentEvent]] = defaultdict(list)
        self._stats_by_run: dict[str, RedactionStats] = defaultdict(RedactionStats)
        self._by_id: dict[str, AgentEvent] = {}

    def record(self, event: AgentEvent | dict[str, Any]) -> AgentEvent:
        """Validate, redact, and store an event."""
        parsed = event if isinstance(event, AgentEvent) else AgentEvent.model_validate(event)
        stats = self._stats_by_run[parsed.run_id]
        redacted, _ = self._redactor.redact_event(parsed, stats=stats)
        self._events_by_run[redacted.run_id].append(redacted)
        self._by_id[redacted.event_id] = redacted
        return redacted

    def get_events(self, run_id: str) -> list[AgentEvent]:
        """Return events for a run in recorded order."""
        return list(self._events_by_run.get(run_id, []))

    def get_event(self, event_id: str) -> AgentEvent | None:
        """Look up a single event by ID."""
        return self._by_id.get(event_id)

    def get_children(self, parent_event_id: str) -> list[AgentEvent]:
        """Return direct child events for a given parent_event_id."""
        parent = self._by_id.get(parent_event_id)
        if parent is None:
            return []
        return [
            e for e in self._events_by_run.get(parent.run_id, [])
            if e.parent_event_id == parent_event_id
        ]

    def get_redaction_stats(self, run_id: str) -> RedactionStats:
        """Return redaction metadata for a run."""
        return self._stats_by_run.get(run_id, RedactionStats())

    def clear_run(self, run_id: str) -> None:
        """Remove all events and stats for a run."""
        events = self._events_by_run.pop(run_id, [])
        for event in events:
            self._by_id.pop(event.event_id, None)
        self._stats_by_run.pop(run_id, None)
