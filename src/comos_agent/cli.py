"""Command-line interface for comos-agent."""

from __future__ import annotations

import argparse
from typing import List, Optional

from . import __version__
from .agent import Agent, describe


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="comos-agent",
        description="A minimal, composable tool-calling agent framework.",
    )
    parser.add_argument("--version", action="version", version=f"comos-agent {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list-tools", help="List registered example tools")

    run = sub.add_parser("run", help="Run a deterministic demo agent loop")
    run.add_argument("--text", default="hello", help="Initial observation text")
    run.add_argument("--steps", type=int, default=3, help="Maximum dispatch steps")
    return parser


def _demo_tools(agent: Agent) -> None:
    def echo(text: str) -> str:
        """Return the input text unchanged."""
        return text

    def upper(text: str) -> str:
        """Convert text to uppercase."""
        return text.upper()

    agent.register(echo)
    agent.register(upper)


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "list-tools":
        agent = Agent()
        _demo_tools(agent)
        for t in agent.tools.values():
            print(describe(t))
        return 0

    if args.command == "run":
        steps = max(1, min(args.steps, 10))
        agent = Agent(max_steps=steps)
        _demo_tools(agent)
        # Deterministic planner: echo once, upper once, then stop.
        state = {"n": 0}

        def planner(tools, observation):
            if state["n"] == 0:
                state["n"] += 1
                return "echo", {"text": observation}
            if state["n"] == 1:
                state["n"] += 1
                return "upper", {"text": observation}
            return None

        agent.planner = planner
        results = agent.run(args.text)
        for i, outcome in enumerate(results, 1):
            print(f"[{i}] {outcome.tool_name or 'stop'} -> {outcome.result!r}")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
