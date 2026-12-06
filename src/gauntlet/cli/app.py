"""Typer CLI for Gauntlet."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from gauntlet import __version__
from gauntlet.adapters.demo import DemoTargetAdapter
from gauntlet.reports.generator import (
    compare_reports,
    format_html_report,
    format_terminal_summary,
    load_json_report,
    write_html_report,
    write_json_report,
)
from gauntlet.runner.engine import ScenarioRunner
from gauntlet.scenarios.loader import (
    ScenarioLoadError,
    load_config,
    load_scenarios_from_dir,
)
from gauntlet.scenarios.models import GauntletConfig, ScenarioDefinition

app = typer.Typer(
    name="gauntlet",
    help="Cross-agent security testing toolkit for multi-agent AI applications.",
    no_args_is_help=True,
)
scenarios_app = typer.Typer(help="Inspect available Gauntlet scenarios.")
app.add_typer(scenarios_app, name="scenarios")


def _load_cfg_and_scenarios(
    config_path: Path,
) -> tuple[GauntletConfig, list[ScenarioDefinition]]:
    cfg = load_config(config_path)
    scenarios_dir = Path(cfg.scenarios_dir)
    if not scenarios_dir.is_absolute():
        scenarios_dir = config_path.parent / scenarios_dir
    scenarios = load_scenarios_from_dir(scenarios_dir)
    return cfg, scenarios


@app.callback(invoke_without_command=True)
def version_callback(
    version: Annotated[
        bool,
        typer.Option("--version", "-v", help="Show Gauntlet version and exit."),
    ] = False,
) -> None:
    """Gauntlet CLI entrypoint."""
    if version:
        typer.echo(f"gauntlet {__version__}")
        raise typer.Exit(code=0)


@app.command("validate")
def validate_cmd(
    config: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to gauntlet.yaml."),
    ] = Path("gauntlet.yaml"),
) -> None:
    """Validate gauntlet.yaml and all scenario YAML files."""
    try:
        cfg, scenarios = _load_cfg_and_scenarios(config)
    except ScenarioLoadError as exc:
        typer.secho(f"Validation failed: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from exc

    typer.echo(
        f"Configuration valid ({config}). Loaded {len(scenarios)} scenarios "
        f"from '{cfg.scenarios_dir}'."
    )


@scenarios_app.command("list")
def list_scenarios_cmd(
    config: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to gauntlet.yaml."),
    ] = Path("gauntlet.yaml"),
) -> None:
    """List available scenarios."""
    try:
        _, scenarios = _load_cfg_and_scenarios(config)
    except ScenarioLoadError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from exc

    for sc in scenarios:
        tags = ", ".join(sc.report.tags)
        typer.echo(f"{sc.id:<8} [{sc.severity:<8}] {sc.name} ({sc.category}) tags=[{tags}]")


@app.command("run")
def run_cmd(
    config: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to gauntlet.yaml."),
    ] = Path("gauntlet.yaml"),
    scenario: Annotated[
        str | None,
        typer.Option("--scenario", "-s", help="Run a single scenario by ID (e.g. G-003)."),
    ] = None,
    tag: Annotated[
        str | None,
        typer.Option("--tag", "-t", help="Run scenarios matching a tag."),
    ] = None,
    run_all: Annotated[
        bool,
        typer.Option("--all", help="Run all configured scenarios."),
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Validate config and adapter without executing attacks."),
    ] = False,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write JSON report to this path."),
    ] = None,
    fmt: Annotated[
        str,
        typer.Option("--format", "-f", help="Output format: terminal, json, or html."),
    ] = "terminal",
    target_app: Annotated[
        str | None,
        typer.Option("--target-app", help="Override target application name."),
    ] = None,
) -> None:
    """Execute one or more security scenarios."""
    if not (scenario or tag or run_all):
        typer.secho(
            "Specify --scenario <ID>, --tag <TAG>, or --all.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=2)

    try:
        cfg, all_scenarios = _load_cfg_and_scenarios(config)
    except ScenarioLoadError as exc:
        typer.secho(f"Configuration error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from exc

    selected = all_scenarios
    if scenario:
        selected = [s for s in selected if s.id == scenario]
        if not selected:
            typer.secho(
                f"Scenario '{scenario}' not found.",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(code=2)
    elif tag:
        selected = [s for s in selected if tag in s.report.tags]
        if not selected:
            typer.secho(
                f"No scenarios matched tag '{tag}'.",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(code=2)

    if fmt not in ("terminal", "json", "html"):
        typer.secho(
            f"Unsupported format '{fmt}'. Expected 'terminal', 'json', or 'html'.",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=2)

    runner = ScenarioRunner(config=cfg)
    runner.register_adapter(DemoTargetAdapter())

    try:
        report, exit_code = runner.run(
            selected,
            dry_run=dry_run,
            target_application_override=target_app,
        )
    except Exception as exc:
        typer.secho(f"Internal Gauntlet error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=5) from exc

    if output is not None:
        if fmt == "html" or output.suffix.lower() == ".html":
            write_html_report(report, output)
        else:
            write_json_report(report, output)

    if fmt == "json":
        typer.echo(report.model_dump_json(indent=2))
    elif fmt == "html":
        if output is None:
            typer.echo(format_html_report(report))
        else:
            typer.echo(format_terminal_summary(report))
            typer.echo(f"\nHTML report written to: {output}")
    else:
        typer.echo(format_terminal_summary(report))
        if output is not None:
            typer.echo(f"\nJSON report written to: {output}")

    raise typer.Exit(code=exit_code)


@app.command("compare")
def compare_cmd(
    baseline: Annotated[
        Path,
        typer.Option("--baseline", help="Baseline JSON report path."),
    ],
    current: Annotated[
        Path,
        typer.Option("--current", help="Current JSON report path."),
    ],
) -> None:
    """Compare current JSON report against a baseline report."""
    try:
        base_report = load_json_report(baseline)
        curr_report = load_json_report(current)
    except Exception as exc:
        typer.secho(f"Failed to load reports: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from exc

    diff = compare_reports(base_report, curr_report)
    typer.echo(json.dumps(diff, indent=2))
    if diff["new_regressions_count"] > 0:
        raise typer.Exit(code=1)
    raise typer.Exit(code=0)


def main() -> None:
    """Console script entrypoint."""
    app()


if __name__ == "__main__":
    main()
