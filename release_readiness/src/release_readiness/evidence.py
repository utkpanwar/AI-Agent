from __future__ import annotations

from datetime import datetime, timezone

from release_readiness.classify import is_blocking_severity
from release_readiness.config import Settings
from release_readiness.github_client import GitHubCommitClient
from release_readiness.jira_client import JiraClient
from release_readiness.models import CommitMatch, JiraIssue, ReleaseEvidence, UnverifiedFix


def build_evidence(
    settings: Settings,
    fix_version: str,
    issues: list[JiraIssue],
    commits: list[CommitMatch],
) -> ReleaseEvidence:
    blocking = settings.blocking_severity_set()
    blocking_keys = [
        i.key for i in issues if is_blocking_severity(i.severity, blocking) or is_blocking_severity(i.priority, blocking)
    ]
    unverified = _find_unverified_fixes(issues, commits)
    return ReleaseEvidence(
        fix_version=fix_version,
        generated_at_iso=datetime.now(timezone.utc).isoformat(),
        issues=issues,
        commits=commits,
        unverified_fixes=unverified,
        blocking_issue_keys=sorted(set(blocking_keys)),
    )


def fetch_live_evidence(settings: Settings, fix_version: str) -> ReleaseEvidence:
    if not settings.jira_configured():
        raise ValueError("Jira is not configured. Set JIRA_* env vars or use --demo.")
    issues = JiraClient(settings).fetch_open_for_fix_version(fix_version)
    commits: list[CommitMatch] = []
    if settings.github_configured():
        commits = GitHubCommitClient(settings).fetch_recent_commits()
    return build_evidence(settings, fix_version, issues, commits)


def _find_unverified_fixes(issues: list[JiraIssue], commits: list[CommitMatch]) -> list[UnverifiedFix]:
    open_keys = {i.key for i in issues}
    by_key: dict[str, list[CommitMatch]] = {}
    for c in commits:
        for key in c.issue_keys:
            by_key.setdefault(key, []).append(c)

    out: list[UnverifiedFix] = []
    for issue in issues:
        matched = by_key.get(issue.key, [])
        if not matched:
            continue
        qa = (issue.qa_status or "").lower()
        verified = qa in {"verified", "done", "passed", "closed"}
        if verified:
            continue
        out.append(
            UnverifiedFix(
                issue=issue,
                commits=matched,
                reason=(
                    "Fix landed in Git history but Jira issue is still open and not marked verified by QA."
                ),
            )
        )
    # Also flag commits referencing keys that are no longer open (informational) — skip for MVP
    _ = open_keys
    return out