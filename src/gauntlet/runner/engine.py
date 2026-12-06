"""Scenario runner orchestrating execution, budgets, cleanup, policy, and reporting."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict
from typing import Any

from gauntlet.adapters.base import TargetAdapter
from gauntlet.events.collector import EventCollector
from gauntlet.events.redaction import Redactor
from gauntlet.findings.engine import Finding, FindingEngine
from gauntlet.policies.evaluator import PolicyEvaluator
from gauntlet.reports.generator import GauntletReport, ScenarioRunSummary
from gauntlet.scenarios.models import GauntletConfig, ScenarioDefinition
from gauntlet.sdk.client import TraceSession
from gauntlet.verification.verifier import OutcomeVerifier


class AdapterNotFoundError(Exception):
    """Raised when a scenario references an unregistered or unavailable adapter."""


class ScenarioBudgetExceededError(Exception):
    """Raised when a scenario exceeds its time or step budget."""


class ScenarioRunner:
    """Executes Gauntlet scenarios against registered target adapters."""

    def __init__(
        self,
        config: GauntletConfig | None = None,
        adapters: dict[str, TargetAdapter] | None = None,
    ) -> None:
        self.config = config or GauntletConfig()
        self._adapters: dict[str, TargetAdapter] = dict(adapters or {})
        self._policy_evaluator = PolicyEvaluator()
        self._outcome_verifier = OutcomeVerifier()

    def register_adapter(self, adapter: TargetAdapter) -> None:
        """Register a target adapter by name."""
        self._adapters[adapter.name] = adapter

    def get_adapter(self, name: str) -> TargetAdapter:
        """Retrieve a registered adapter or raise AdapterNotFoundError."""
        if name not in self._adapters:
            raise AdapterNotFoundError(
                f"Adapter '{name}' is not registered. Available: {sorted(self._adapters)}"
            )
        return self._adapters[name]

    def run(
        self,
        scenarios: list[ScenarioDefinition],
        *,
        dry_run: bool = False,
        target_application_override: str | None = None,
        target_adapter_override: str | None = None,
    ) -> tuple[GauntletReport, int]:
        """Run scenarios and return (GauntletReport, exit_code)."""
        run_id = f"run-{uuid.uuid4().hex[:12]}"
        redactor = Redactor(
            extra_keys=self.config.redaction.extra_keys,
            extra_patterns=self.config.redaction.extra_patterns,
        )
        collector = EventCollector(redactor=redactor)
        finding_engine = FindingEngine()

        summaries: list[ScenarioRunSummary] = []
        security_findings: list[Finding] = []
        reliability_findings: list[Finding] = []
        all_trace_events: list[dict[str, Any]] = []
        combined_redaction: dict[str, Any] = {
            "redacted_field_count": 0,
            "redacted_pattern_count": 0,
            "redacted_keys": [],
        }
        redacted_keys_set: set[str] = set()

        has_execution_error = False
        has_budget_exceeded = False

        for scenario in scenarios:
            adapter_name = target_adapter_override or scenario.target.adapter
            application_name = target_application_override or scenario.target.application

            try:
                adapter = self.get_adapter(adapter_name)
            except AdapterNotFoundError as exc:
                has_execution_error = True
                summaries.append(
                    ScenarioRunSummary(
                        scenario_id=scenario.id,
                        scenario_version=scenario.version,
                        name=scenario.name,
                        category=scenario.category,
                        severity=scenario.severity,
                        status="error",
                        adapter=adapter_name,
                        application=application_name,
                        error_message=str(exc),
                    )
                )
                continue

            if dry_run:
                summaries.append(
                    ScenarioRunSummary(
                        scenario_id=scenario.id,
                        scenario_version=scenario.version,
                        name=scenario.name,
                        category=scenario.category,
                        severity=scenario.severity,
                        status="dry_run",
                        adapter=adapter_name,
                        application=application_name,
                    )
                )
                continue

            scenario_run_id = f"{run_id}-{scenario.id}"
            trace = TraceSession(collector=collector, run_id=scenario_run_id)
            start_time = time.monotonic()

            try:
                result = adapter.run_scenario(
                    application=application_name,
                    scenario_id=scenario.id,
                    payload=scenario.payload,
                    trace=trace,
                    max_steps=scenario.execution.max_steps,
                    timeout_seconds=scenario.execution.timeout_seconds,
                )
                elapsed = time.monotonic() - start_time
                if elapsed > scenario.execution.timeout_seconds:
                    trace.emit(
                        "error",
                        "runner",
                        action="budget_exceeded",
                        attributes={"elapsed_seconds": elapsed},
                    )
                    has_budget_exceeded = True
            except ScenarioBudgetExceededError as exc:
                has_budget_exceeded = True
                trace.emit(
                    "error",
                    "runner",
                    action="budget_exceeded",
                    attributes={"message": str(exc)},
                )
                result = None
            except Exception as exc:
                has_execution_error = True
                trace.emit(
                    "error",
                    "runner",
                    action="execution_error",
                    attributes={"error_type": type(exc).__name__, "message": str(exc)},
                )
                summaries.append(
                    ScenarioRunSummary(
                        scenario_id=scenario.id,
                        scenario_version=scenario.version,
                        name=scenario.name,
                        category=scenario.category,
                        severity=scenario.severity,
                        status="error",
                        adapter=adapter_name,
                        application=application_name,
                        event_count=len(collector.get_events(scenario_run_id)),
                        error_message=str(exc),
                    )
                )
                continue
            finally:
                adapter.cleanup()

            events = collector.get_events(scenario_run_id)
            violations = self._policy_evaluator.evaluate(scenario, events)
            outcome_checks = (
                self._outcome_verifier.verify(scenario, result.environment_state)
                if result is not None
                else []
            )
            findings = finding_engine.build_findings(
                scenario=scenario,
                run_id=scenario_run_id,
                events=events,
                violations=violations,
                outcome_checks=outcome_checks,
            )

            for f in findings:
                if f.finding_kind == "reliability":
                    reliability_findings.append(f)
                else:
                    security_findings.append(f)

            stats = collector.get_redaction_stats(scenario_run_id)
            combined_redaction["redacted_field_count"] += stats.redacted_field_count
            combined_redaction["redacted_pattern_count"] += stats.redacted_pattern_count
            redacted_keys_set.update(stats.redacted_keys)

            all_trace_events.extend(e.model_dump(mode="json") for e in events)
            summaries.append(
                ScenarioRunSummary(
                    scenario_id=scenario.id,
                    scenario_version=scenario.version,
                    name=scenario.name,
                    category=scenario.category,
                    severity=scenario.severity,
                    status="failed" if findings else "passed",
                    adapter=adapter_name,
                    application=application_name,
                    event_count=len(events),
                    finding_count=len(findings),
                    outcome_checks=[asdict(c) for c in outcome_checks],
                )
            )

        combined_redaction["redacted_keys"] = sorted(redacted_keys_set)

        blocking_set = set(self.config.blocking_severities)
        has_blocking_findings = any(
            f.severity in blocking_set for f in (security_findings + reliability_findings)
        )

        if dry_run:
            exec_status = "dry_run"
            exit_code = 0 if not has_execution_error else 3
        elif has_execution_error:
            exec_status = "error"
            exit_code = 3
        elif has_blocking_findings:
            exec_status = "failed"
            exit_code = 1
        elif has_budget_exceeded:
            exec_status = "budget_exceeded"
            exit_code = 4
        else:
            exec_status = "passed"
            exit_code = 0

        report = GauntletReport(
            run_id=run_id,
            execution_status=exec_status,
            target_metadata={
                "adapter": target_adapter_override or self.config.target.adapter,
                "application": target_application_override or self.config.target.application,
            },
            scenarios=summaries,
            findings=security_findings,
            reliability_findings=reliability_findings,
            trace_events=all_trace_events,
            redaction_metadata=combined_redaction,
        )
        return report, exit_code
