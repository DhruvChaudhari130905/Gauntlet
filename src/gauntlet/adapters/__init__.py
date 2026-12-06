"""Adapter registry and base types."""

from gauntlet.adapters.base import ApplicationRunResult, TargetAdapter
from gauntlet.adapters.crewai import CrewAIAdapter
from gauntlet.adapters.demo import DemoTargetAdapter
from gauntlet.adapters.langgraph import LangGraphAdapter, OptionalDependencyError

__all__ = [
    "ApplicationRunResult",
    "CrewAIAdapter",
    "DemoTargetAdapter",
    "LangGraphAdapter",
    "OptionalDependencyError",
    "TargetAdapter",
]
