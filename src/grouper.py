from collections import defaultdict

from src.models import Issue


def filter_by_fix_version(issues: list[Issue], fix_version: str) -> list[Issue]:
    fv = fix_version.strip()
    if not fv:
        return issues
    matched = [i for i in issues if fv in i.fix_versions]
    if matched:
        return matched
    # CSV export may already be scoped by JQL — use all rows if Fix Version column empty
    if all(not i.fix_versions for i in issues):
        return issues
    return matched


def filter_by_release_scope(issues: list[Issue], config: dict) -> list[Issue]:
    release = config.get("release", {}) or {}
    mode = (release.get("scope_mode") or "fix_version").lower()

    if mode == "label":
        label = (release.get("release_label") or "").strip()
        if not label:
            return issues
        label_l = label.lower()
        matched = [i for i in issues if label_l in {x.lower() for x in i.labels}]
        if matched:
            return matched
        if all(not i.labels for i in issues):
            return issues
        return matched

    if mode == "fix_version":
        return filter_by_fix_version(issues, release.get("fix_version") or "")

    if mode in ("jql", "export"):
        # CSV export or live JQL already scoped
        return issues

    return issues


def open_issues(issues: list[Issue]) -> list[Issue]:
    return [i for i in issues if i.is_open]


def group_by_platform(issues: list[Issue]) -> dict[str, list[Issue]]:
    groups: dict[str, list[Issue]] = defaultdict(list)
    for issue in issues:
        for p in issue.platforms:
            groups[p].append(issue)
    return dict(groups)


def group_by_area(issues: list[Issue]) -> dict[str, list[Issue]]:
    groups: dict[str, list[Issue]] = defaultdict(list)
    for issue in issues:
        for a in issue.areas:
            groups[a].append(issue)
    return dict(groups)


def count_by_priority(issues: list[Issue]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for issue in issues:
        counts[issue.priority_normalized] += 1
    return dict(counts)