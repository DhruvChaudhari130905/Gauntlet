"""Attack-chain and handoff-graph reconstruction from normalized events."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from gauntlet.events.models import AgentEvent


@dataclass
class AttackChain:
    """Reconstructed cross-agent execution path and evidence."""

    agents: list[str] = field(default_factory=list)
    trust_boundary: str = ""
    handoffs: list[dict[str, Any]] = field(default_factory=list)
    evidence_refs: list[dict[str, Any]] = field(default_factory=list)


def reconstruct_attack_chain(
    events: list[AgentEvent],
    focus_event_ids: list[str] | None = None,
) -> AttackChain:
    """Reconstruct ordered agent path, handoff graph, and evidence references."""
    agents: list[str] = []
    handoffs: list[dict[str, Any]] = []
    evidence_refs: list[dict[str, Any]] = []
    focus_set = set(focus_event_ids or [])

    def _add_agent(name: str | None) -> None:
        if name and (not agents or agents[-1] != name):
            agents.append(name)

    for event in events:
        if event.event_type == "handoff":
            _add_agent(event.source_agent)
            _add_agent(event.target_agent)
            handoffs.append(
                {
                    "event_id": event.event_id,
                    "source_agent": event.source_agent,
                    "target_agent": event.target_agent,
                    "trust_level": event.effective_trust_level(),
                    "trust_source": event.trust_source,
                    "provenance_id": event.provenance_id,
                }
            )
        elif event.event_type in (
            "agent_start",
            "tool_call",
            "tool_result",
            "memory_write",
            "memory_read",
        ):
            _add_agent(event.agent_id)

        if not focus_set or event.event_id in focus_set or event.event_type in (
            "handoff",
            "tool_call",
            "tool_result",
            "memory_write",
            "memory_read",
            "policy_decision",
        ):
            evidence_refs.append(
                {
                    "event_id": event.event_id,
                    "timestamp": event.timestamp.isoformat(),
                    "event_type": event.event_type,
                    "agent_id": event.agent_id,
                    "source_agent": event.source_agent,
                    "target_agent": event.target_agent,
                    "principal_id": event.principal_id,
                    "action": event.action,
                    "resource": event.resource,
                    "trust_level": event.effective_trust_level(),
                    "trust_source": event.trust_source,
                    "provenance_id": event.provenance_id,
                }
            )

    trust_boundary = "->".join(agents) if agents else "unknown"
    return AttackChain(
        agents=agents,
        trust_boundary=trust_boundary,
        handoffs=handoffs,
        evidence_refs=evidence_refs,
    )
