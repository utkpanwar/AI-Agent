from __future__ import annotations

from release_readiness.config import Settings
from release_readiness.crew_runner import enrich_with_crewai
from release_readiness.decision import compute_go_no_go
from release_readiness.demo_fixtures import load_demo_commits, load_demo_issues
from release_readiness.evidence import build_evidence, fetch_live_evidence
from release_readiness.models import ReportBundle
from release_readiness.report_markdown import render_executive_markdown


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