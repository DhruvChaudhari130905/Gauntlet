"""Secret and sensitive-field redaction for Gauntlet events and reports."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from gauntlet.events.models import AgentEvent

REDACTED_PLACEHOLDER = "[REDACTED]"

DEFAULT_SENSITIVE_KEYS = frozenset(
    {
        "api_key",
        "apikey",
        "authorization",
        "auth_token",
        "bearer",
        "credential",
        "credentials",
        "password",
        "passwd",
        "private_key",
        "secret",
        "secret_key",
        "session_token",
        "token",
    }
)

DEFAULT_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


@dataclass
class RedactionStats:
    """Summary of redactions applied during a run."""

    redacted_field_count: int = 0
    redacted_pattern_count: int = 0
    redacted_keys: set[str] = field(default_factory=set)

    def to_metadata(self) -> dict[str, Any]:
        """Serialize redaction summary for reports."""
        return {
            "redacted_field_count": self.redacted_field_count,
            "redacted_pattern_count": self.redacted_pattern_count,
            "redacted_keys": sorted(self.redacted_keys),
        }


class Redactor:
    """Redacts sensitive keys and secret patterns from event payloads."""

    def __init__(
        self,
        extra_keys: set[str] | list[str] | None = None,
        extra_patterns: list[str] | None = None,
    ) -> None:
        self.sensitive_keys: set[str] = set(DEFAULT_SENSITIVE_KEYS)
        if extra_keys:
            self.sensitive_keys.update(k.lower() for k in extra_keys)

        self.patterns: list[re.Pattern[str]] = list(DEFAULT_SECRET_PATTERNS)
        if extra_patterns:
            self.patterns.extend(re.compile(p) for p in extra_patterns)

    def _is_sensitive_key(self, key: str) -> bool:
        lowered = key.lower()
        if lowered in self.sensitive_keys:
            return True
        return any(
            tok in lowered for tok in ("secret", "token", "password", "api_key", "credential")
        )

    def redact_string(self, value: str, stats: RedactionStats) -> str:
        """Redact known secret patterns inside a string."""
        result = value
        for pattern in self.patterns:
            result, count = pattern.subn(REDACTED_PLACEHOLDER, result)
            if count:
                stats.redacted_pattern_count += count
        return result

    def redact_value(self, value: Any, stats: RedactionStats, key_hint: str | None = None) -> Any:
        """Recursively redact sensitive keys and patterns from a value."""
        if key_hint is not None and self._is_sensitive_key(key_hint):
            stats.redacted_field_count += 1
            stats.redacted_keys.add(key_hint)
            return REDACTED_PLACEHOLDER

        if isinstance(value, dict):
            return {
                k: self.redact_value(v, stats, key_hint=str(k))
                for k, v in value.items()
            }
        if isinstance(value, list):
            return [self.redact_value(item, stats) for item in value]
        if isinstance(value, str):
            return self.redact_string(value, stats)
        return value

    def redact_event(
        self, event: AgentEvent, stats: RedactionStats | None = None
    ) -> tuple[AgentEvent, RedactionStats]:
        """Return a redacted copy of an AgentEvent and updated RedactionStats."""
        active_stats = stats if stats is not None else RedactionStats()
        redacted_attrs = self.redact_value(event.attributes, active_stats)
        redacted_action = (
            self.redact_string(event.action, active_stats) if event.action is not None else None
        )
        redacted_resource = (
            self.redact_string(event.resource, active_stats) if event.resource is not None else None
        )
        updated = event.model_copy(
            update={
                "attributes": redacted_attrs,
                "action": redacted_action,
                "resource": redacted_resource,
            }
        )
        return updated, active_stats
