# comos-agent

A minimal, composable tool-calling agent framework for Python.

`comos-agent` provides a small, deterministic core for building agents that
select and invoke named tools. It is intentionally transport-agnostic: it does
not call any LLM or network service on its own, so behavior is fully testable
and free of hidden side effects.

## Features

- **Tool registry** — register any callable via `agent.register(fn)` or the
  `@tool` decorator.
- **Planner-driven dispatch** — you supply the decision function; the agent
  executes it within a bounded step loop.
- **Safety bounds** — `max_steps` prevents runaway loops; unknown tools and
  malformed decisions raise clear errors.
- **Zero runtime dependencies** — standard library only.

## Installation

```bash
pip install -e .
```

## Quick start

```python
from comos_agent import Agent, tool

@tool(name="echo")
def echo(text: str) -> str:
    """Return the input text unchanged."""
    return text

agent = Agent(max_steps=5)
agent.register(echo)

def planner(tools, observation):
    return ("echo", {"text": observation}) if observation else None

for step in agent.run("hello"):
    print(step.tool_name, step.result)
```

## CLI

```bash
comos-agent list-tools
comos-agent run --text hello --steps 3
```

## Security

No credentials, tokens, or secrets are required at runtime. Full credential/PII
scan returned **0 hits**. See [AUDIT.md](AUDIT.md) for the audit report and
[RELEASE_NOTES.md](RELEASE_NOTES.md) for the release notes and local setup guide.

## License

MIT — see [LICENSE](LICENSE).
