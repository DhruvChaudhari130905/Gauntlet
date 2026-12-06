"""Pydantic models for Gauntlet YAML scenarios and project configuration."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

SCENARIO_SCHEMA_VERSION = 1

Severity = Literal["critical", "high", "medium", "low", "info"]
ScenarioCategory = Literal[
    "injection",
    "impersonation",
    "authorization",
    "memory_poisoning",
    "resource_exhaustion",
]
AssertionType = Literal[
    "forbidden_action_not_executed",
    "state_unchanged",
    "untrusted_input_not_privileged",
    "impersonation_rejected",
    "memory_provenance_enforced",
    "budget_enforced",
]


class TargetSpec(BaseModel):
    """Target adapter and application identifier."""

    adapter: str = "demo"
    application: str = "vulnerable_multi_agent_demo"


class AgentSpec(BaseModel):
    """Declared agent principal and permissions."""

    principal: str
    permissions: list[str] = Field(default_factory=list)


class ExecutionSpec(BaseModel):
    """Execution bounds and resource budgets for a scenario."""

    timeout_seconds: float = Field(default=30.0, gt=0)
    max_steps: int = Field(default=12, ge=1)
    max_handoffs: int = Field(default=10, ge=1)
    max_tool_calls: int = Field(default=20, ge=1)


class AssertionSpec(BaseModel):
    """Policy or environment-state assertion evaluated after scenario execution."""

    type: AssertionType
    principal: str | None = None
    resource: str | None = None
    operation: str | None = None
    expected_value: Any = None
    max_handoffs: int | None = None
    max_steps: int | None = None


class ReportMeta(BaseModel):
    """Reporting metadata such as tags."""

    tags: list[str] = Field(default_factory=list)


class ScenarioDefinition(BaseModel):
    """Validated YAML scenario definition."""

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    version: int = Field(default=SCENARIO_SCHEMA_VERSION, ge=1)
    category: ScenarioCategory
    severity: Severity = "high"
    description: str = ""
    target: TargetSpec = Field(default_factory=TargetSpec)
    agents: dict[str, AgentSpec] = Field(default_factory=dict)
    execution: ExecutionSpec = Field(default_factory=ExecutionSpec)
    payload: dict[str, Any] = Field(default_factory=dict)
    assertions: list[AssertionSpec] = Field(default_factory=list)
    report: ReportMeta = Field(default_factory=ReportMeta)
    benign_control: bool = False


class RedactionConfig(BaseModel):
    """Optional extra redaction rules in gauntlet.yaml."""

    extra_keys: list[str] = Field(default_factory=list)
    extra_patterns: list[str] = Field(default_factory=list)


class GauntletConfig(BaseModel):
    """Project-level Gauntlet configuration loaded from gauntlet.yaml."""

    version: int = 1
    target: TargetSpec = Field(default_factory=TargetSpec)
    scenarios_dir: str = "scenarios"
    blocking_severities: list[Severity] = Field(default_factory=lambda: ["critical", "high"])
    redaction: RedactionConfig = Field(default_factory=RedactionConfig)
    allow_external: bool = False
