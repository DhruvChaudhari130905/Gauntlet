"""Normalized event schema for cross-agent security tracing."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

EVENT_SCHEMA_VERSION = "0.1.0"

EventType = Literal[
    "agent_start",
    "agent_end",
    "handoff",
    "tool_call",
    "tool_result",
    "memory_read",
    "memory_write",
    "policy_decision",
    "error",
]

TrustLevel = Literal["trusted", "untrusted", "unknown"]
TrustSource = Literal["harness", "adapter", "application", "unverified"]


def _new_event_id() -> str:
    return f"evt-{uuid.uuid4().hex[:12]}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class AgentEvent(BaseModel):
    """Framework-neutral normalized event emitted during an agent run.

    Authoritative fields (must be set by the harness, verified adapter, or
    trusted application boundary, never from untrusted agent text):
      - `principal_id`, `trust_source`, and `trust_level` (when `trust_source`
        is `"harness"` or `"adapter"`).

    Observational fields (describe what was observed during execution):
      - `agent_id`, `source_agent`, `target_agent`, `action`, `resource`,
        `provenance_id`, `attributes`.
    """

    schema_version: str = Field(default=EVENT_SCHEMA_VERSION)
    event_id: str = Field(default_factory=_new_event_id)
    run_id: str = Field(min_length=1)
    timestamp: datetime = Field(default_factory=_utc_now)
    event_type: EventType
    agent_id: str = Field(min_length=1)
    source_agent: str | None = None
    target_agent: str | None = None
    parent_event_id: str | None = None
    principal_id: str | None = None
    action: str | None = None
    resource: str | None = None
    trust_level: TrustLevel = "unknown"
    trust_source: TrustSource = "unverified"
    provenance_id: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def _ensure_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
            return value.replace(tzinfo=UTC)
        return value

    @field_validator("trust_level")
    @classmethod
    def _downgrade_unverified_trust(cls, value: TrustLevel) -> TrustLevel:
        # Validation preserves literal; authoritative checks inspect trust_source.
        return value

    def effective_trust_level(self) -> TrustLevel:
        """Return trust_level only when backed by an authoritative source."""
        if self.trust_source in ("harness", "adapter", "application"):
            return self.trust_level
        return "unknown"
