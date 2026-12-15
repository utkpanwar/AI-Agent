import re

from src.models import GoNoGoResult, Issue

_STATUS_ALIASES: dict[str, set[str]] = {
    "dev completed": {"dev completed"},
    "in qa": {"in qa", "qa in progress"},
    "rfqa": {"rfqa", "ready for qa"},
    "in dev": {"in dev", "dev in progress"},
    "reopened": {"reopened", "re opened", "re open"},
}


def _normalize_status(status: str) -> str:
    s = (status or "").strip().lower()
    s = s.replace("-", " ")
    return re.sub(r"\s+", " ", s)


def _expand_status_config(raw_statuses: list[str]) -> set[str]:
    expanded: set[str] = set()
    for raw in raw_statuses:
        key = _normalize_status(raw)
        expanded.add(key)
        for alias_key, aliases in _STATUS_ALIASES.items():
            if key == alias_key or key in aliases:
                expanded |= aliases
    return expanded


def _status_triggers_no_go(status: str, no_go_statuses: set[str]) -> bool:
    normalized = _normalize_status(status)
    return normalized in no_go_statuses


def _priority_triggers_no_go(issue: Issue, configured_priorities: list[str]) -> bool:
    allowed = {p.strip().lower() for p in configured_priorities}
    raw = (issue.priority or "").strip().lower()
    return raw in allowed


def _matches_no_go_scenario(issue: Issue, config: dict) -> bool:
    if not issue.is_open:
        return False
    cfg = config.get("go_no_go", {})
    priorities = cfg.get("no_go_priorities", ["Blocker", "Critical"])
    statuses = _expand_status_config(cfg.get("no_go_statuses", []))
    return _priority_triggers_no_go(issue, priorities) and _status_triggers_no_go(
        issue.status, statuses
    )


def evaluate_go_no_go(open_issues: list[Issue], config: dict) -> GoNoGoResult:
    cfg = config.get("go_no_go", {})
    policy_desc = cfg.get(
        "policy_description",
        "NO-GO when priority is Blocker/Critical AND status is Dev Completed, In QA, RFQA, In Dev, or Reopened",
    )

    triggers = [i for i in open_issues if _matches_no_go_scenario(i, config)]

    if triggers:
        failed = [
            f"{policy_desc} ({len(triggers)} issue(s) matched)",
        ]
        for issue in sorted(triggers, key=lambda x: x.key):
            failed.append(
                f"  - {issue.key}: {issue.priority} / {issue.status} — {issue.summary[:70]}"
            )
        return GoNoGoResult(
            decision="NO-GO",
            failed_rules=failed,
            passed_rules=[],
            trigger_issues=triggers,
        )

    return GoNoGoResult(
        decision="GO",
        failed_rules=[],
        passed_rules=[policy_desc],
        trigger_issues=[],
    )