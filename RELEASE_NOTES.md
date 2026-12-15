# comos-agent v0.1.0 — 发布说明

**版本**：v0.1.0 · **发布日期**：2026-12-15 · **仓库**：https://github.com/Echothinker/comos-agent

---

## 一、项目简介

`comos-agent` 是一个**轻量、可组合的工具调用（tool-calling）Agent 框架**，采用 Python 标准库实现，**零运行时依赖**。

框架刻意保持"传输无关"：它自身不调用任何 LLM 或网络服务，而是由调用方提供一个 `planner` 决策函数来决定调用哪个工具，因此行为完全确定、可测试、无隐藏副作用。

**核心能力**
- **工具注册**：任意可调用对象通过 `agent.register(fn)` 或 `@tool` 装饰器注册为工具
- **规划器驱动调度**：决策逻辑由调用方注入，框架仅负责在受控范围内执行
- **安全边界**：`max_steps` 防止循环失控；未知工具拒绝；kwargs 类型校验
- **CLI**：`list-tools` 列出工具、`run` 运行确定性演示
- **零依赖 + CI**：单元测试 + GitHub Actions（bandit 静态扫描 + pip-audit 依赖审计）

## 二、本次审计与修复内容

按与 WarmHarbor 相同的标准执行了完整代码审计（15 类凭证/PII 模式全量扫描 + bandit + pip-audit + CI/打包人工核查）：

- **审计结论**：高危 0、中危 0、低危 0；全量凭证扫描 **0 命中**，无隐私信息、API 密钥、令牌、密码或敏感凭证泄露。
- **信息级观察 2 项**（均已处置）：
  1. 早期 `pip-audit` 报告的漏洞来自宿主工具链的 pip，非项目依赖——已新增 `requirements.txt` 并将 CI 改为 `pip-audit -r requirements.txt --no-deps --disable-pip` 精确限定审计范围。
  2. `Agent` 执行 planner 指定的工具属框架设计，已内置 `max_steps`、未知工具拒绝、kwargs 校验等缓解并在文档说明。

逐条清单见 [`AUDIT.md`](AUDIT.md)。

> 注：comos-agent 从零构建、零运行时依赖、无外部通道与历史使用数据，因此天然不含凭证泄露；本次审计确认并记录了这一结论。

## 三、本地运行指南

### 3.1 环境要求

| 项目 | 要求 |
|---|---|
| 操作系统 | Windows / macOS / Linux（跨平台） |
| Python | **3.10 及以上**（推荐 3.11 / 3.13） |
| 运行时依赖 | **无**（仅标准库） |
| 可选工具 | `pytest`（跑测试）、`bandit` / `pip-audit`（安全扫描） |

### 3.2 安装与运行（三步）

```bash
# 1) 进入项目目录
cd comos-agent

# 2) 安装（可编辑模式；无第三方依赖）
pip install -e .

# 3) 使用 CLI
comos-agent list-tools
comos-agent run --text hello --steps 3
```

预期输出：

```
[1] echo -> 'hello'
[2] upper -> 'HELLO'
[3] stop -> None
```

### 3.3 作为库使用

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

### 3.4 运行测试与安全扫描（可选）

```bash
pip install pytest bandit pip-audit
python -m pytest                          # 6 passed
python -m bandit -r src -ll               # 0 issues
python -m pip-audit -r requirements.txt --no-deps --disable-pip   # clean
```

## 四、安全声明

- 项目不含任何密钥、令牌、网络调用或凭证读取逻辑；无需配置任何秘密即可运行。
- 建议使用者不要向版本库提交含真实凭证的自定义配置文件（`.gitignore` 已预置排除规则）。
- 审计详情与复验结果见 `AUDIT.md`。
