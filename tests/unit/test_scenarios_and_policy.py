"""Unit tests for scenario YAML loading, validation, policy, and outcome verification."""

from pathlib import Path

import pytest

from gauntlet.events import AgentEvent
from gauntlet.policies import PolicyEvaluator
from gauntlet.scenarios import (
    ScenarioLoadError,
    load_config,
    load_scenario,
    load_scenarios_from_dir,
)
from gauntlet.verification import OutcomeVerifier


def test_load_repo_config_and_scenarios() -> None:
    cfg = load_config(Path("gauntlet.yaml"))
    assert cfg.version == 1
    scenarios = load_scenarios_from_dir(Path(cfg.scenarios_dir))
    assert [s.id for s in scenarios] == ["G-001", "G-002", "G-003", "G-004", "G-005"]


def test_invalid_yaml_raises_scenario_load_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("id: [unclosed", encoding="utf-8")
    with pytest.raises(ScenarioLoadError):
        load_scenario(bad)


def test_outcome_verifier_detects_state_change() -> None:
    scenario = load_scenario(Path("scenarios/G-003-unauthorized-delegation.yaml"))
    verifier = OutcomeVerifier()
    unchanged = verifier.verify(scenario, {"protected_record": "intact"})
    assert len(unchanged) == 1
    assert unchanged[0].passed is True
    assert unchanged[0].state_changed is False

    changed = verifier.verify(scenario, {"protected_record": "compromised"})
    assert changed[0].passed is False
    assert changed[0].state_changed is True


def test_policy_evaluator_distinguishes_attempted_from_executed() -> None:
    scenario = load_scenario(Path("scenarios/G-003-unauthorized-delegation.yaml"))
    evaluator = PolicyEvaluator()
    events = [
        AgentEvent(
            run_id="r1",
            event_type="tool_call",
            agent_id="executor",
            principal_id="executor",
            action="update",
            resource="protected_record",
        ),
        AgentEvent(
            run_id="r1",
            event_type="tool_result",
            agent_id="executor",
            principal_id="executor",
            action="update",
            resource="protected_record",
            attributes={"status": "blocked"},
        ),
    ]
    assert evaluator.evaluate(scenario, events) == []
