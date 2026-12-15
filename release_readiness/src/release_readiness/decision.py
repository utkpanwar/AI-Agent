from __future__ import annotations

from release_readiness.models import GoNoGoDecision, ReleaseEvidence, Verdict


def compute_go_no_go(evidence: ReleaseEvidence) -> GoNoGoDecision:
    open_count = len(evidence.issues)
    blocking_count = len(evidence.blocking_issue_keys)
    unverified_count = len(evidence.unverified_fixes)
    rationale: list[str] = []

    if blocking_count > 0:
        verdict = Verdict.NO_GO
        rationale.append(f"{blocking_count} open blocker/critical issue(s) for this fix version.")
    elif unverified_count >= 5:
        verdict = Verdict.NO_GO
        rationale.append(f"{unverified_count} fixes in Git lack QA verification on still-open tickets.")
    elif unverified_count > 0:
        verdict = Verdict.GO_WITH_RISKS
        rationale.append(f"{unverified_count} fix(es) need QA sign-off before ship.")
    elif open_count == 0:
        verdict = Verdict.GO
        rationale.append("No open Jira issues tagged with this fix version.")
    else:
        verdict = Verdict.GO_WITH_RISKS
        rationale.append(f"{open_count} non-blocking open issue(s) remain; review before ship.")

    if unverified_count and verdict != Verdict.NO_GO:
        rationale.append("Cross-check commit messages against QA status in Jira.")

    return GoNoGoDecision(
        verdict=verdict,
        rationale=rationale,
        blocking_count=blocking_count,
        open_count=open_count,
        unverified_fix_count=unverified_count,
    )