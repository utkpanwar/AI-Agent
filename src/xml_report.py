from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from xml.dom import minidom

from src.grouper import count_by_priority, group_by_area, group_by_platform
from src.models import GoNoGoResult, Issue


def _release_scope_attrs(config: dict, release_title: str) -> dict[str, str]:
    release = config.get("release", {}) or {}
    mode = (release.get("scope_mode") or "").lower()
    attrs: dict[str, str] = {"title": release_title, "scope_mode": mode}
    if release.get("release_label"):
        attrs["release_label"] = str(release["release_label"])
    if release.get("fix_version"):
        attrs["fix_version"] = str(release["fix_version"])
    if release.get("dashboard_url"):
        attrs["dashboard_url"] = str(release["dashboard_url"])
    return attrs


def _issue_el(parent: ET.Element, tag: str, issue: Issue, jira_base_url: str = "") -> None:
    el = ET.SubElement(
        parent,
        tag,
        {
            "key": issue.key,
            "priority": issue.priority,
            "priority_normalized": issue.priority_normalized,
            "status": issue.status,
            "is_open": "true" if issue.is_open else "false",
            "is_blocker": "true" if issue.is_blocker else "false",
        },
    )
    ET.SubElement(el, "summary").text = issue.summary
    ET.SubElement(el, "platforms").text = ", ".join(issue.platforms)
    ET.SubElement(el, "areas").text = ", ".join(issue.areas)
    if jira_base_url:
        browse = ET.SubElement(el, "browse_url")
        browse.text = issue.jira_browse_url(jira_base_url)


def _rag(open_p1: int, open_p2: int) -> str:
    if open_p1 > 0:
        return "RED"
    if open_p2 > 0:
        return "AMBER"
    return "GREEN"


def build_xml_report(
    config: dict,
    release_title: str,
    open_issues: list[Issue],
    all_scoped: list[Issue],
    go_no_go: GoNoGoResult,
    verification_gaps: list[Issue],
    jira_base_url: str = "",
) -> str:
    product = config.get("release", {}).get("product_name", "Smart TV")
    platform_names = {p["id"]: p.get("display_name", p["id"]) for p in config.get("platforms", [])}
    area_names = {a["id"]: a.get("display_name", a["id"]) for a in config.get("functional_areas", [])}
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    root = ET.Element(
        "release_readiness",
        {
            "product": product,
            "generated_utc": generated,
            "decision": go_no_go.decision,
            "open_in_scope": str(len(open_issues)),
            "total_scoped": str(len(all_scoped)),
        },
    )

    scope_el = ET.SubElement(root, "release_scope")
    for key, value in _release_scope_attrs(config, release_title).items():
        scope_el.set(key, value)

    decision_el = ET.SubElement(root, "go_no_go")
    ET.SubElement(decision_el, "policy").text = (config.get("go_no_go", {}) or {}).get(
        "policy_description", ""
    )
    if go_no_go.failed_rules:
        failed = ET.SubElement(decision_el, "failed_criteria")
        for line in go_no_go.failed_rules:
            if line.startswith("  - "):
                ET.SubElement(failed, "item").text = line[4:].strip()
            else:
                ET.SubElement(failed, "item").text = line.lstrip("- ").strip()
    if go_no_go.passed_rules:
        passed = ET.SubElement(decision_el, "passed_criteria")
        for line in go_no_go.passed_rules:
            ET.SubElement(passed, "item").text = line

    triggers_el = ET.SubElement(decision_el, "triggers")
    for issue in sorted(go_no_go.trigger_issues, key=lambda x: x.key):
        _issue_el(triggers_el, "issue", issue, jira_base_url)

    platforms_el = ET.SubElement(root, "platform_status")
    by_platform = group_by_platform(open_issues)
    for pid in [p["id"] for p in config.get("platforms", [])]:
        plist = by_platform.get(pid, [])
        pri = count_by_priority(plist)
        p1, p2 = pri.get("P1", 0), pri.get("P2", 0)
        ET.SubElement(
            platforms_el,
            "platform",
            {
                "id": pid,
                "name": platform_names.get(pid, pid),
                "rag": _rag(p1, p2),
                "open": str(len(plist)),
                "p1": str(p1),
                "p2": str(p2),
            },
        )
    unassigned = by_platform.get("unassigned", [])
    if unassigned:
        pri = count_by_priority(unassigned)
        p1, p2 = pri.get("P1", 0), pri.get("P2", 0)
        ET.SubElement(
            platforms_el,
            "platform",
            {
                "id": "unassigned",
                "name": "Unassigned platform",
                "rag": _rag(p1, p2),
                "open": str(len(unassigned)),
                "p1": str(p1),
                "p2": str(p2),
            },
        )

    areas_el = ET.SubElement(root, "functional_areas")
    by_area = group_by_area(open_issues)
    for aid in sorted(by_area.keys(), key=lambda x: area_names.get(x, x)):
        alist = by_area[aid]
        pri = count_by_priority(alist)
        ET.SubElement(
            areas_el,
            "area",
            {
                "id": aid,
                "name": area_names.get(aid, aid),
                "open": str(len(alist)),
                "p1": str(pri.get("P1", 0)),
                "p2": str(pri.get("P2", 0)),
            },
        )

    blockers_el = ET.SubElement(root, "open_blockers")
    blockers = [i for i in open_issues if i.is_blocker or i.priority_normalized == "P1"]
    for issue in sorted(blockers, key=lambda x: x.key):
        _issue_el(blockers_el, "issue", issue, jira_base_url)

    gaps_el = ET.SubElement(root, "verification_gaps")
    for issue in verification_gaps[:30]:
        _issue_el(gaps_el, "issue", issue, jira_base_url)

    rough = ET.tostring(root, encoding="unicode")
    parsed = minidom.parseString(rough)
    return parsed.toprettyxml(indent="  ", encoding=None)