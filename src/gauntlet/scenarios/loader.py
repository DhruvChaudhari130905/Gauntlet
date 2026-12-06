"""YAML loader and validator for Gauntlet scenarios and configuration."""

from __future__ import annotations

from pathlib import Path

import yaml

from gauntlet.scenarios.models import GauntletConfig, ScenarioDefinition


class ScenarioLoadError(Exception):
    """Raised when a configuration or scenario YAML file is invalid."""


def load_config(config_path: str | Path) -> GauntletConfig:
    """Load and validate a gauntlet.yaml configuration file."""
    path = Path(config_path)
    if not path.exists():
        raise ScenarioLoadError(f"Configuration file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ScenarioLoadError(f"Invalid YAML in {path}: {exc}") from exc
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ScenarioLoadError(f"Configuration in {path} must be a YAML mapping")
    try:
        return GauntletConfig.model_validate(raw)
    except Exception as exc:
        raise ScenarioLoadError(f"Invalid configuration in {path}: {exc}") from exc


def load_scenario(scenario_path: str | Path) -> ScenarioDefinition:
    """Load and validate a single scenario YAML file."""
    path = Path(scenario_path)
    if not path.exists():
        raise ScenarioLoadError(f"Scenario file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ScenarioLoadError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ScenarioLoadError(f"Scenario in {path} must be a YAML mapping")
    try:
        return ScenarioDefinition.model_validate(raw)
    except Exception as exc:
        raise ScenarioLoadError(f"Invalid scenario schema in {path}: {exc}") from exc


def load_scenarios_from_dir(scenarios_dir: str | Path) -> list[ScenarioDefinition]:
    """Load all *.yaml / *.yml scenarios from a directory sorted by ID."""
    directory = Path(scenarios_dir)
    if not directory.exists() or not directory.is_dir():
        raise ScenarioLoadError(f"Scenarios directory not found: {directory}")
    files = sorted(list(directory.glob("*.yaml")) + list(directory.glob("*.yml")))
    scenarios = [load_scenario(file_path) for file_path in files]
    return sorted(scenarios, key=lambda s: s.id)
