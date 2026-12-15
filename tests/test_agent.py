"""Unit tests for the comos-agent core."""

import pytest

from comos_agent import Agent, Tool, tool
from comos_agent.agent import ToolError, describe


def test_register_and_invoke():
    agent = Agent()

    def add(a: int, b: int) -> int:
        """Add two numbers."""
        return a + b

    registered = agent.register(add)
    assert isinstance(registered, Tool)
    assert "add" in agent.tools
    assert agent.tools["add"].invoke(2, 3) == 5


def test_duplicate_registration_rejected():
    agent = Agent()
    agent.register(lambda: None, name="x")
    with pytest.raises(ToolError):
        agent.register(lambda: None, name="x")


def test_tool_decorator():
    @tool(name="echo", description="Echo input")
    def echo(text: str) -> str:
        return text

    agent = Agent()
    agent.register(echo)
    assert agent.tools["echo"].invoke("hi") == "hi"
    assert "Echo input" in describe(agent.tools["echo"])


def test_step_and_run_with_planner():
    agent = Agent(max_steps=5)

    def echo(text: str) -> str:
        return text

    agent.register(echo)
    calls = {"n": 0}

    def planner(tools, observation):
        if calls["n"] < 2:
            calls["n"] += 1
            return "echo", {"text": f"v{calls['n']}"}
        return None

    agent.planner = planner
    results = agent.run("start")
    assert len(results) == 3
    assert results[0].result == "v1"
    assert results[-1].tool_name is None


def test_unknown_tool_raises():
    agent = Agent(planner=lambda tools, obs: ("missing", {}))
    with pytest.raises(ToolError):
        agent.step("x")


def test_max_steps_validation():
    with pytest.raises(ValueError):
        Agent(max_steps=0)
