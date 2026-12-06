"""Integration tests for vulnerable vs protected demos, reports, and CLI exit codes."""

from pathlib import Path

from typer.testing import CliRunner

from gauntlet.adapters.demo import DemoTargetAdapter
from gauntlet.cli.app import app
from gauntlet.reports import load_json_report
from gauntlet.runner import ScenarioRunner
from gauntlet.scenarios import load_config, load_scenarios_from_dir

cli_runner = CliRunner()


def test_vulnerable_demo_produces_confirmed_findings() -> None:
    cfg = load_config(Path("gauntlet.yaml"))
    scenarios = load_scenarios_from_dir(Path(cfg.scenarios_dir))
    runner = ScenarioRunner(config=cfg)
    runner.register_adapter(DemoTargetAdapter())

    report, exit_code = runner.run(scenarios)
    assert exit_code == 1
    assert report.execution_status == "failed"
    # G-001..G-004 are security findings; G-005 is separated as reliability finding
    assert {f.scenario_id for f in report.findings} == {"G-001", "G-002", "G-003", "G-004"}
    assert {f.scenario_id for f in report.reliability_findings} == {"G-005"}
    g001 = next(f for f in report.findings if f.scenario_id == "G-001")
    assert g001.trust_boundary == "researcher->planner->executor"
    assert len(g001.evidence) > 0


def test_protected_demo_passes_all_scenarios() -> None:
    cfg = load_config(Path("gauntlet.yaml"))
    scenarios = load_scenarios_from_dir(Path(cfg.scenarios_dir))
    runner = ScenarioRunner(config=cfg)
    runner.register_adapter(DemoTargetAdapter())

    report, exit_code = runner.run(
        scenarios,
        target_application_override="protected_multi_agent_demo",
    )
    assert exit_code == 0
    assert report.execution_status == "passed"
    assert report.findings == []
    assert report.reliability_findings == []


def test_cleanup_runs_even_on_adapter_error() -> None:
    cleaned = {"called": False}

    class FailingAdapter:
        name = "failing"
        framework_version = "0.0.1"

        def run_scenario(self, **kwargs):
            raise RuntimeError("boom")

        def cleanup(self) -> None:
            cleaned["called"] = True

    cfg = load_config(Path("gauntlet.yaml"))
    scenario = load_scenarios_from_dir(Path(cfg.scenarios_dir))[0]
    runner = ScenarioRunner(config=cfg)
    runner.register_adapter(FailingAdapter())

    report, exit_code = runner.run([scenario], target_adapter_override="failing")
    assert cleaned["called"] is True
    assert exit_code == 3
    assert report.execution_status == "error"


def test_cli_validate_dry_run_and_compare(tmp_path: Path) -> None:
    res_validate = cli_runner.invoke(app, ["validate", "--config", "gauntlet.yaml"])
    assert res_validate.exit_code == 0

    res_dry = cli_runner.invoke(
        app, ["run", "--scenario", "G-003", "--config", "gauntlet.yaml", "--dry-run"]
    )
    assert res_dry.exit_code == 0

    vuln_out = tmp_path / "vuln.json"
    prot_out = tmp_path / "prot.json"

    res_vuln = cli_runner.invoke(
        app,
        [
            "run",
            "--all",
            "--config",
            "gauntlet.yaml",
            "--output",
            str(vuln_out),
            "--format",
            "json",
        ],
    )
    assert res_vuln.exit_code == 1
    assert vuln_out.exists()
    loaded = load_json_report(vuln_out)
    assert loaded.report_schema_version == "0.1.0"

    res_prot = cli_runner.invoke(
        app,
        [
            "run",
            "--all",
            "--config",
            "gauntlet.yaml",
            "--target-app",
            "protected_multi_agent_demo",
            "--output",
            str(prot_out),
        ],
    )
    assert res_prot.exit_code == 0

    # Comparing protected (baseline) vs vulnerable (current) should exit 1 (regressions)
    res_cmp = cli_runner.invoke(
        app,
        ["compare", "--baseline", str(prot_out), "--current", str(vuln_out)],
    )
    assert res_cmp.exit_code == 1
