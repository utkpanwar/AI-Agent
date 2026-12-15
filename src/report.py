from datetime import datetime, timezone

from src.grouper import count_by_priority, group_by_area, group_by_platform
from src.models import GoNoGoResult, Issue


def _platform_display(config: dict) -> dict[str, str]:
    return {p["id"]: p.get("display_name", p["id"]) for p in config.get("platforms", [])}


def _area_display(config: dict) -> dict[str, str]:
    return {a["id"]: a.get("display_name", a["id"]) for a in config.get("functional_areas", [])}


def _rag(open_p1: int, open_p2: int) -> str:
    if open_p1 > 0:
        return "RED"
    if open_p2 > 0:
        return "AMBER"
    return "GREEN"


def _issue_row(issue: Issue) -> str:
    platforms = ", ".join(issue.platforms)
    areas = ", ".join(issue.areas)
    return f"| {issue.key} | {issue.priority_normalized} | {issue.status} | {platforms} | {areas} | {issue.summary[:80]} |"


def _release_scope_line(config: dict, release_title: str) -> str:
    release = config.get("release", {}) or {}
    mode = (release.get("scope_mode") or "").lower()
    if mode == "label" and release.get("release_label"):
        return f"**Release scope:** {release_title} (label `{release['release_label']}`)  "
    if mode == "fix_version" and release.get("fix_version"):
        return f"**Fix version:** `{release['fix_version']}`  "
    if release.get("jql"):
        return f"**Release scope:** {release_title}  "
    return f"**Release scope:** {release_title}  "


def build_markdown_report(
    config: dict,
    release_title: str,
    open_issues: list[Issue],
    all_scoped: list[Issue],
    go_no_go: GoNoGoResult,
    verification_gaps: list[Issue],
    jira_base_url: str = "",
) -> str:
    product = config.get("release", {}).get("product_name", "Smart TV")
    platform_names = _platform_display(config)
    area_names = _area_display(config)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    dashboard = (config.get("release", {}) or {}).get("dashboard_url", "")

    lines: list[str] = [
        f"# Release Readiness — {product}",
        "",
        _release_scope_line(config, release_title),
    ]
    if dashboard:
        lines.append(f"**Jira dashboard:** {dashboard}  ")
    lines.extend(
        [
            f"**Generated:** {now}  ",
            f"## Decision: **{go_no_go.decision}**",
            "",
        ]
    )

    if go_no_go.decision == "NO-GO":
        lines.append("### Failed criteria")
        for f in go_no_go.failed_rules:
            if f.startswith("  - "):
                lines.append(f)
            else:
                lines.append(f"- {f}")
        lines.append("")
        if go_no_go.trigger_issues:
            lines.extend(
                [
                    "### NO-GO triggers (Blocker/Critical + target status)",
                    "",
                    "| Key | Priority | Status | Summary |",
                    "|-----|----------|--------|---------|",
                ]
            )
            for issue in sorted(go_no_go.trigger_issues, key=lambda x: x.key):
                lines.append(
                    f"| {issue.key} | {issue.priority} | {issue.status} | {issue.summary[:80]} |"
                )
            lines.append("")
    else:
        lines.append("### Passed criteria")
        for p in go_no_go.passed_rules:
            lines.append(f"- {p}")
        lines.append("")

    lines.extend(
        [
            "## Executive summary",
            "",
            f"- **Open issues (in scope):** {len(open_issues)}",
            f"- **Total issues in export/query:** {len(all_scoped)}",
            "",
        ]
    )

    by_platform = group_by_platform(open_issues)
    lines.extend(["## Platform status", "", "| Platform | RAG | Open | P1 | P2 |", "|----------|-----|------|----|----|"])
    for pid, cfg in [(p["id"], p) for p in config.get("platforms", [])]:
        plist = by_platform.get(pid, [])
        pri = count_by_priority(plist)
        p1, p2 = pri.get("P1", 0), pri.get("P2", 0)
        name = platform_names.get(pid, pid)
        lines.append(f"| {name} | {_rag(p1, p2)} | {len(plist)} | {p1} | {p2} |")
    unassigned = by_platform.get("unassigned", [])
    if unassigned:
        pri = count_by_priority(unassigned)
        p1, p2 = pri.get("P1", 0), pri.get("P2", 0)
        lines.append(f"| Unassigned platform | {_rag(p1, p2)} | {len(unassigned)} | {p1} | {p2} |")
    lines.append("")

    by_area = group_by_area(open_issues)
    lines.extend(["## Functional areas (open)", "", "| Area | Open | P1 | P2 |", "|------|------|----|----|"])
    for aid in sorted(by_area.keys(), key=lambda x: area_names.get(x, x)):
        alist = by_area[aid]
        pri = count_by_priority(alist)
        name = area_names.get(aid, aid)
        lines.append(
            f"| {name} | {len(alist)} | {pri.get('P1', 0)} | {pri.get('P2', 0)} |"
        )
    lines.append("")

    blockers = [i for i in open_issues if i.is_blocker or i.priority_normalized == "P1"]
    lines.extend(["## Open blockers (P1 + release-blocker)", ""])
    if blockers:
        lines.extend(
            [
                "| Key | Priority | Status | Platform | Area | Summary |",
                "|-----|----------|--------|----------|------|---------|",
            ]
        )
        for issue in sorted(blockers, key=lambda x: x.key):
            lines.append(_issue_row(issue))
    else:
        lines.append("_None._")
    lines.append("")

    lines.extend(["## Verification gaps (fix in Git, Jira not cleared)", ""])
    if verification_gaps:
        lines.extend(
            [
                "_Commits reference these keys but issue status still indicates open / awaiting QA._",
                "",
                "| Key | Status | Summary |",
                "|-----|--------|---------|",
            ]
        )
        for issue in verification_gaps[:30]:
            lines.append(f"| {issue.key} | {issue.status} | {issue.summary[:100]} |")
    else:
        lines.append("_None (or no commit log provided)._")
    lines.append("")

    if jira_base_url:
        lines.extend(["## Links", ""])
        for issue in blockers[:10]:
            lines.append(f"- [{issue.key}]({issue.jira_browse_url(jira_base_url)}) — {issue.summary[:60]}")
        lines.append("")

    lines.append("---")
    lines.append("_Automated report — confirm with QA sign-off before production release._")
    return "\n".join(lines)


def optional_executive_blurb(markdown: str) -> str:
    import os

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return markdown
    try:
        import requests

        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        prompt = (
            "Write 3 short bullets for a PM (no hype) summarizing this release readiness report:\n\n"
            + markdown[:6000]
        )
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 200,
            },
            timeout=30,
        )
        if resp.ok:
            text = resp.json()["choices"][0]["message"]["content"].strip()
            return markdown.replace(
                "## Executive summary",
                "## Executive summary\n\n" + text + "\n",
                1,
            )
    except Exception:
        pass
    return markdown