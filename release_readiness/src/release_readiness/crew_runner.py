from __future__ import annotations

import json
import os
from typing import Literal

from release_readiness.config import Settings
from release_readiness.models import GoNoGoDecision, ReleaseEvidence


def enrich_with_crewai(
    settings: Settings,
    evidence: ReleaseEvidence,
    decision: GoNoGoDecision,
    base_markdown: str,
) -> tuple[str, Literal["crewai", "deterministic"]]:
    """Optional CrewAI narrative on top of deterministic report body."""
    if not settings.openai_api_key:
        os.environ.pop("OPENAI_API_KEY", None)
        return base_markdown, "deterministic"

    os.environ["OPENAI_API_KEY"] = settings.openai_api_key
    if settings.openai_model_name:
        os.environ.setdefault("OPENAI_MODEL_NAME", settings.openai_model_name)

    try:
        from crewai import Agent, Crew, Process, Task
    except ImportError:
        return base_markdown, "deterministic"

    evidence_blob = json.dumps(
        {
            "fix_version": evidence.fix_version,
            "decision": decision.model_dump(),
            "issues": [i.model_dump() for i in evidence.issues],
            "unverified_fixes": [u.model_dump() for u in evidence.unverified_fixes],
        },
        indent=2,
    )

    release_analyst = Agent(
        role="Smart TV Release Analyst",
        goal="Explain release risk clearly for PM and engineering leadership.",
        backstory=(
            "You have shipped OTT apps on Android TV, Samsung Tizen, and LG webOS. "
            "You speak in short executive bullets backed by Jira keys."
        ),
        verbose=False,
        allow_delegation=False,
    )

    task = Task(
        description=(
            "Using ONLY the evidence JSON, write a 6-10 bullet executive narrative for a Go/No-Go meeting. "
            "Call out platform-specific blockers, regression areas (Live Playback, EPG, Login/OTP, Concurrency), "
            "and any Git fixes awaiting QA. Do not invent issues.\n\n"
            f"Evidence JSON:\n{evidence_blob}"
        ),
        expected_output="Markdown bullet list under heading '## Agent narrative (CrewAI)'.",
        agent=release_analyst,
    )

    crew = Crew(agents=[release_analyst], tasks=[task], process=Process.sequential, verbose=False)
    result = crew.kickoff()
    narrative = str(result).strip()
    if not narrative:
        return base_markdown, "deterministic"

    combined = f"{base_markdown}\n\n---\n\n{narrative}\n"
    return combined, "crewai"