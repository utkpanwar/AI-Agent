# Agent-GNG

**Agent name:** `Agent-GNG`  
**Role:** Smart TV **Go / No-Go** release readiness and regression summarizer  
**Platforms:** Android TV, Samsung Tizen (`.wgt`), LG webOS  

## One-liner

Answers *“Are we good to ship this fix version, and what blocks us?”* by combining Jira, Git history, and optional CrewAI narrative.

## Entry point

```bash
agent-gng --demo --no-llm --print-report
```

See [README.md](./README.md) and [DEMO.md](./DEMO.md).