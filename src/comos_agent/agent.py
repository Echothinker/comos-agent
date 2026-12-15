"""Core agent primitives: a registry of named tools and a dispatch loop.

The framework is transport-agnostic: it does not call any LLM or network
service on its own. Callers supply a ``planner`` callable that decides which
tool to invoke, keeping the agent fully deterministic and testable.
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class ToolError(Exception):
    """Raised when a tool cannot be registered or invoked."""


@dataclass(frozen=True)
class Tool:
    """A named, callable tool with an optional description."""

    name: str
    func: Callable[..., Any]
    description: str = ""

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        return self.func(*args, **kwargs)


def tool(name: Optional[str] = None, description: str = "") -> Callable:
    """Decorator that registers a function as a :class:`Tool`.

    Example::

        @tool(name="echo")
        def echo(text: str) -> str:
            return text
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        tool_name = name or func.__name__
        func.__comos_tool__ = Tool(
            name=tool_name,
            func=func,
            description=description or (func.__doc__ or "").strip(),
        )
        return func

    return decorator


@dataclass
class AgentResult:
    """Outcome of a single agent decision step."""

    tool_name: Optional[str]
    result: Any
    trace: List[str] = field(default_factory=list)


class Agent:
    """A tool-calling agent driven by a caller-supplied planner.

    Args:
        planner: callable ``(tools, observation) -> (tool_name, kwargs)`` or
            ``None`` to terminate. The planner never executes tools itself.
        max_steps: safety bound on the number of dispatch iterations.
    """

    def __init__(
        self,
        planner: Optional[Callable[[Dict[str, Tool], Any], Optional[tuple]]] = None,
        max_steps: int = 10,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be >= 1")
        self.planner = planner
        self.max_steps = max_steps
        self._tools: Dict[str, Tool] = {}

    def register(self, candidate: Any, *, name: Optional[str] = None) -> Tool:
        """Register a callable or an already-decorated tool function."""
        instance = getattr(candidate, "__comos_tool__", None)
        if instance is None:
            if not callable(candidate):
                raise ToolError("tool must be callable")
            instance = Tool(
                name=name or getattr(candidate, "__name__", "anonymous"),
                func=candidate,
                description=(candidate.__doc__ or "").strip(),
            )
        if instance.name in self._tools:
            raise ToolError(f"duplicate tool name: {instance.name}")
        self._tools[instance.name] = instance
        return instance

    @property
    def tools(self) -> Dict[str, Tool]:
        return dict(self._tools)

    def step(self, observation: Any = None) -> AgentResult:
        """Execute exactly one planner decision."""
        if self.planner is None:
            raise ToolError("no planner configured")
        decision = self.planner(self.tools, observation)
        if decision is None:
            return AgentResult(tool_name=None, result=None)
        tool_name, kwargs = decision
        if tool_name not in self._tools:
            raise ToolError(f"unknown tool: {tool_name}")
        if kwargs is None:
            kwargs = {}
        if not isinstance(kwargs, dict):
            raise ToolError("tool kwargs must be a mapping")
        result = self._tools[tool_name].invoke(**kwargs)
        return AgentResult(tool_name=tool_name, result=result, trace=[tool_name])

    def run(self, observation: Any = None) -> List[AgentResult]:
        """Run up to ``max_steps`` decisions, honoring a ``None`` stop signal."""
        results: List[AgentResult] = []
        current = observation
        for _ in range(self.max_steps):
            outcome = self.step(current)
            results.append(outcome)
            if outcome.tool_name is None:
                break
            current = outcome.result
        return results


def describe(tool_instance: Tool) -> str:
    """Return a compact human/LLM readable description of a tool."""
    signature = inspect.signature(tool_instance.func)
    return f"{tool_instance.name}{signature}: {tool_instance.description}".strip()
