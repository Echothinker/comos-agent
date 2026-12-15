"""comos-agent: a minimal, composable tool-calling agent framework."""

__version__ = "0.1.0"

from .agent import Agent, Tool, tool

__all__ = ["Agent", "Tool", "tool", "__version__"]
