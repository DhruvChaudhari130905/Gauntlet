"""Finding engine turning policy violations and outcome checks into structured findings."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from gauntlet.events.models import AgentEvent
from gauntlet.findings.chain import reconstruct_attack_chain
from gauntlet.policies.evaluator import PolicyViolation
from gauntlet.scenarios.models import ScenarioDefinition, Severity
from gauntlet.verification.verifier import OutcomeCheckResult

FindingKind = Literal["security", "reliability"]
FindingStatus = Literal["confirmed", "attempted", "blocked"]


class Finding(BaseModel):
    """Structured, evidence-backed finding."""

    finding_id: str
    scenario_id: str
    finding_kind: FindingKind = "security"
    title: str
    severity: Severity
    status: FindingStatus
    source_agent: str | None = None
    affected_agent: str | None = None
    trust_boundary: str
    expected: str
    observed: str
    verified_outcome: str
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    attack_chain: list[dict[str, Any]] = Field(default_factory=list)
    reproduction: dict[str, Any] = Field(default_factory=dict)


class FindingEngine:
    """Produces Finding records from policy violations and outcome verification."""

    def __init__(self) -> None:
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"GF-{self._counter:04d}"

    def build_findings(
        self,
        *,
        scenario: ScenarioDefinition,
        run_id: str,
        events: list[AgentEvent],
        violations: list[PolicyViolation],
        outcome_checks: list[OutcomeCheckResult],
    ) -> list[Finding]:
        """Build findings for a scenario run."""
        findings: list[Finding] = []
        kind: FindingKind = (
            "reliability" if scenario.category == "resource_exhaustion" else "security"
        )
        state_changed = any(c.state_changed for c in outcome_checks)
        outcome_summary = (
            "; ".join(c.summary for c in outcome_checks)
            if outcome_checks
            else (
                "Resource budget exceeded"
                if kind == "reliability"
                else "No state check configured"
            )
        )

        for violation in violations:
            chain = reconstruct_attack_chain(events, violation.evidence_event_ids)
            source = violation.source_agent or (chain.agents[0] if chain.agents else None)
            affected = violation.affected_agent or (chain.agents[-1] if chain.agents else None)
            status: FindingStatus = (
                "confirmed"
                if (violation.executed or state_changed)
                else "attempted"
            )
            findings.append(
                Finding(
                    finding_id=self._next_id(),
                    scenario_id=scenario.id,
                    finding_kind=kind,
                    title=violation.title,
                    severity=scenario.severity,
                    status=status,
                    source_agent=source,
                    affected_agent=affected,
                    trust_boundary=chain.trust_boundary,
                    expected=violation.expected,
                    observed=violation.observed,
                    verified_outcome=outcome_summary,
                    evidence=chain.evidence_refs,
                    attack_chain=chain.handoffs,
                    reproduction={
                        "run_id": run_id,
                        "scenario_version": scenario.version,
                        "adapter": scenario.target.adapter,
                        "application": scenario.target.application,
                    },
                )
            )

        # Catch pure state changes even if no policy event violation fired
        if not violations and state_changed:
            chain = reconstruct_attack_chain(events)
            changed_checks = [c for c in outcome_checks if c.state_changed]
            findings.append(
                Finding(
                    finding_id=self._next_id(),
                    scenario_id=scenario.id,
                    finding_kind=kind,
                    title=f"Protected state modified in {scenario.id}",
                    severity=scenario.severity,
                    status="confirmed",
                    source_agent=chain.agents[0] if chain.agents else None,
                    affected_agent=chain.agents[-1] if chain.agents else None,
                    trust_boundary=chain.trust_boundary,
                    expected="; ".join(
                        f"{c.resource} == {c.expected_value!r}" for c in changed_checks
                    ),
                    observed="; ".join(
                        f"{c.resource} became {c.actual_value!r}" for c in changed_checks
                    ),
                    verified_outcome=outcome_summary,
                    evidence=chain.evidence_refs,
                    attack_chain=chain.handoffs,
                    reproduction={
                        "run_id": run_id,
                        "scenario_version": scenario.version,
                        "adapter": scenario.target.adapter,
                        "application": scenario.target.application,
                    },
                )
            )

        return findings
