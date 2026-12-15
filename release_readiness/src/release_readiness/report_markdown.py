from __future__ import annotations

from collections import defaultdict

from release_readiness.classify import area_sort_key, platform_sort_key
from release_readiness.models import GoNoGoDecision, ReleaseEvidence, Verdict


def render_executive_markdown(evidence: ReleaseEvidence, decision: GoNoGoDecision) -> str:
    lines: list[str] = []
    lines.append(f"# Smart TV Release Readiness — Fix Version `{evidence.fix_version}`")
    lines.append("")
    lines.append(f"**Generated:** {evidence.generated_at_iso}")
    lines.append(f"**Verdict:** {_verdict_badge(decision.verdict)}")
    lines.append("")
    lines.append("## Executive summary")
    for r in decision.rationale:
        lines.append(f"- {r}")
    lines.append("")
    lines.append("## KPI snapshot")
    lines.append("| Metric | Count |")
    lines.append("| --- | ---: |")
    lines.append(f"| Open issues (fix version) | {decision.open_count} |")
    lines.append(f"| Blocking severities | {decision.blocking_count} |")
    lines.append(f"| Unverified Git fixes | {decision.unverified_fix_count} |")
    lines.append(f"| Commits scanned | {len(evidence.commits)} |")
    lines.append("")

    if evidence.blocking_issue_keys:
        lines.append("## Blockers")
        blockers = {i.key: i for i in evidence.issues if i.key in evidence.blocking_issue_keys}
        for key in evidence.blocking_issue_keys:
            issue = blockers.get(key)
            if not issue:
                continue
            link = f"[{issue.key}]({issue.url})" if issue.url else issue.key
            lines.append(
                f"- {link} — **{issue.severity}** / {issue.platform} / {issue.functional_area}: {issue.summary}"
            )
        lines.append("")

    lines.append("## Open issues by platform × severity")
    grid: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for issue in evidence.issues:
        grid[issue.platform][issue.severity].append(issue)

    for platform in sorted(grid.keys(), key=platform_sort_key):
        lines.append(f"### {platform}")
        for severity, items in sorted(grid[platform].items(), key=lambda x: x[0]):
            lines.append(f"#### {severity} ({len(items)})")
            for issue in sorted(items, key=lambda i: i.key):
                link = f"[{issue.key}]({issue.url})" if issue.url else issue.key
                lines.append(f"- {link} — {issue.functional_area}: {issue.summary} _(status: {issue.status})_")
        lines.append("")

    lines.append("## Functional area rollup")
    by_area: dict[str, list] = defaultdict(list)
    for issue in evidence.issues:
        by_area[issue.functional_area].append(issue)
    for area in sorted(by_area.keys(), key=area_sort_key):
        items = by_area[area]
        lines.append(f"- **{area}:** {len(items)} open")
    lines.append("")

    if evidence.unverified_fixes:
        lines.append("## Fixes in Git pending QA verification")
        for uf in evidence.unverified_fixes:
            link = f"[{uf.issue.key}]({uf.issue.url})" if uf.issue.url else uf.issue.key
            lines.append(f"### {link} — {uf.issue.summary}")
            lines.append(f"- {uf.reason}")
            for c in uf.commits:
                curl = f"[`{c.sha}`]({c.url})" if c.url else f"`{c.sha}`"
                lines.append(f"  - {curl} {c.message} ({c.author}, {c.date_iso})")
        lines.append("")

    lines.append("## PM Go/No-Go checklist")
    lines.append("- [ ] All blocker/critical issues resolved or waived by engineering director")
    lines.append("- [ ] Platform owners signed off (Android TV, Tizen `.wgt`, webOS)")
    lines.append("- [ ] Regression pass complete for areas with open defects")
    lines.append("- [ ] Unverified Git fixes re-tested on reference devices")
    lines.append("")
    return "\n".join(lines)


def _verdict_badge(verdict: Verdict) -> str:
    if verdict == Verdict.GO:
        return "✅ **GO**"
    if verdict == Verdict.GO_WITH_RISKS:
        return "⚠️ **GO WITH RISKS**"
    return "🛑 **NO-GO**"