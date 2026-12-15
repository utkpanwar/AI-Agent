from __future__ import annotations

from agent_gng.config import Settings
from agent_gng.crew_runner import enrich_with_crewai
from agent_gng.decision import compute_go_no_go
from agent_gng.demo_fixtures import load_demo_commits, load_demo_issues
from agent_gng.evidence import build_evidence, fetch_live_evidence
from agent_gng.models import ReportBundle
from agent_gng.report_markdown import render_executive_markdown


def run_pipeline(
    settings: Settings,
    fix_version: str,
    *,
    demo: bool = False,
    use_llm: bool = True,
) -> ReportBundle:
    if demo:
        issues = load_demo_issues()
        commits = load_demo_commits()
        evidence = build_evidence(settings, fix_version, issues, commits)
    else:
        evidence = fetch_live_evidence(settings, fix_version)

    decision = compute_go_no_go(evidence)
    markdown = render_executive_markdown(evidence, decision)
    source = "deterministic"
    if use_llm:
        markdown, source = enrich_with_crewai(settings, evidence, decision, markdown)

    return ReportBundle(
        evidence=evidence,
        decision=decision,
        markdown=markdown,
        narrative_source=source,
    )