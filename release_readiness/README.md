# Smart TV Release Readiness & Regression Summarizer

Agentic automation for PM release checkpoints across **Android TV**, **Samsung Tizen (`.wgt`)**, and **LG webOS**.

Before every fix version ship, the tool answers: **Are we good to go, and what are the open blockers?**

## What it does

1. **Jira** — Loads open bugs for a target `fixVersion` (live API or demo fixtures).
2. **Grouping** — Buckets issues by platform, severity, and functional area (Live Playback, EPG, Login/OTP, Concurrency).
3. **Git cross-check** — Matches recent commit messages to Jira keys and flags fixes that landed in code but are **not QA-verified** on still-open tickets.
4. **Go/No-Go** — Applies a configurable blocking-severity policy and renders an executive Markdown report.
5. **CrewAI (optional)** — Adds a short leadership narrative on top of the deterministic report when `OPENAI_API_KEY` is set.
6. **Slack (optional)** — Posts a summary via incoming webhook.

## Quick start (PM demo — no credentials)

```bash
cd release_readiness
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
release-readiness --demo --no-llm --print-report
```

Outputs land in `reports/release-readiness-2026.12.1.md`.

## Live Jira + GitHub

Copy `.env.example` to `.env` and fill in credentials (never commit `.env`).

```bash
release-readiness --fix-version 2026.12.1 --no-llm
```

| Variable | Purpose |
| --- | --- |
| `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` | Jira Cloud REST |
| `JIRA_PROJECT_KEY` | e.g. `STV` |
| `GITHUB_TOKEN`, `GITHUB_REPO` | Commit scan (`owner/repo`) |
| `BLOCKING_SEVERITIES` | Comma list (default includes P0/P1/Blocker/Critical) |
| `OPENAI_API_KEY` | Enable CrewAI narrative |
| `SLACK_WEBHOOK_URL` | Optional post |

### Jira field notes

Severity is read from `priority` and, when present, `customfield_10016` (common Atlassian severity field — rename in `jira_client.py` if your site differs).

Platform and functional area are inferred from summary, labels, and components using rules in `src/release_readiness/classify.py`. Tune patterns there for your taxonomy.

## Architecture

```mermaid
flowchart LR
  Jira[Jira REST] --> Evidence[Evidence builder]
  Git[GitHub commits] --> Evidence
  Evidence --> Rules[Go/No-Go rules]
  Rules --> MD[Markdown report]
  MD --> CrewAI[CrewAI narrative optional]
  CrewAI --> Out[reports/ + Slack]
```

**Design choice:** API fetch, grouping, and Go/No-Go logic are **deterministic Python** (reliable for automation). CrewAI adds PM-facing wording only.

## PM demo script

See [DEMO.md](./DEMO.md) for a 5-minute walkthrough.

## Development

```bash
pytest
```