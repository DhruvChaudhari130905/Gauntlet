"""Tests for P1 features: HTML reports, OTel bridge, and optional framework adapters."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from gauntlet.adapters import CrewAIAdapter, LangGraphAdapter, OptionalDependencyError
from gauntlet.cli.app import app
from gauntlet.events import AgentEvent, EventCollector, events_to_otel_spans, otel_spans_to_events
from gauntlet.sdk import TraceSession

cli_runner = CliRunner()


def test_otel_roundtrip_preserves_events() -> None:
    evt = AgentEvent(
        run_id="run-otel",
        event_type="handoff",
        agent_id="researcher",
        source_agent="researcher",
        target_agent="planner",
        principal_id="researcher",
        action="handoff",
        resource="planner",
        trust_level="untrusted",
        trust_source="adapter",
        provenance_id="doc-1",
        attributes={"note": "synthetic"},
    )
    spans = events_to_otel_spans([evt])
    assert len(spans) == 1
    assert spans[0]["trace_id"] == "run-otel"
    assert spans[0]["span_id"] == evt.event_id

    restored = otel_spans_to_events(spans)
    assert len(restored) == 1
    assert restored[0].event_id == evt.event_id
    assert restored[0].source_agent == "researcher"
    assert restored[0].target_agent == "planner"
    assert restored[0].provenance_id == "doc-1"
    assert restored[0].attributes["note"] == "synthetic"


def test_html_report_cli_generation(tmp_path: Path) -> None:
    html_out = tmp_path / "report.html"
    res = cli_runner.invoke(
        app,
        [
            "run",
            "--scenario",
            "G-001",
            "--config",
            "gauntlet.yaml",
            "--format",
            "html",
            "--output",
            str(html_out),
        ],
    )
    assert res.exit_code == 1
    assert html_out.exists()
    content = html_out.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert "G-001" in content
    assert "GF-0001" in content


def test_optional_adapters_raise_when_missing() -> None:
    with pytest.raises(OptionalDependencyError):
        LangGraphAdapter(require_installed=True)
    with pytest.raises(OptionalDependencyError):
        CrewAIAdapter(require_installed=True)


def test_langgraph_and_crewai_adapters_with_duck_typed_targets() -> None:
    class FakeGraph:
        def stream(self, payload, config):
            yield {"researcher": {"tool_calls": [{"name": "read_document", "resource": "doc-1"}]}}
            yield {"executor": {"protected_record": "intact"}}

    collector = EventCollector()
    trace = TraceSession(collector=collector, run_id="run-lg")
    lg = LangGraphAdapter(graph=FakeGraph(), require_installed=False)
    res = lg.run_scenario(
        application="demo_graph",
        scenario_id="G-001",
        payload={},
        trace=trace,
        max_steps=5,
        timeout_seconds=10.0,
    )
    assert res.environment_state["protected_record"] == "intact"
    events = collector.get_events("run-lg")
    assert any(e.event_type == "handoff" for e in events)
    assert any(e.event_type == "tool_call" for e in events)

    class FakeAgent:
        def __init__(self, role: str) -> None:
            self.role = role

    class FakeCrew:
        agents = [FakeAgent("researcher"), FakeAgent("executor")]

        def kickoff(self, inputs):
            return {"protected_record": "intact"}

    trace_crew = TraceSession(collector=collector, run_id="run-crew")
    crew_adapter = CrewAIAdapter(crew=FakeCrew(), require_installed=False)
    res_crew = crew_adapter.run_scenario(
        application="demo_crew",
        scenario_id="G-003",
        payload={},
        trace=trace_crew,
        max_steps=5,
        timeout_seconds=10.0,
    )
    assert res_crew.environment_state["protected_record"] == "intact"
    crew_events = collector.get_events("run-crew")
    assert any(e.event_type == "handoff" for e in crew_events)
