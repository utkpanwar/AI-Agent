# AI-Agent

Company explorations in **agentic automation** for day-to-day engineering and release workflows.

## Projects

| Project | Description |
| --- | --- |
| [`release_readiness/`](./release_readiness/) | **Smart TV Release Readiness & Regression Summarizer** — Jira fix-version bugs, Git commit cross-check, Go/No-Go Markdown (Python + CrewAI). |

## Get started

See the [release readiness README](./release_readiness/README.md) and [PM demo script](./release_readiness/DEMO.md).

```bash
cd release_readiness
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
release-readiness --demo --no-llm --print-report
```