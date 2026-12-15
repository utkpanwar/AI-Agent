import csv
from pathlib import Path

from src.models import Issue
from src.normalize import (
    classify_issue,
    load_config_maps,
    normalize_priority,
    parse_jira_labels,
    parse_list_field,
)


def _header_index(headers: list[str], aliases: list[str]) -> int | None:
    for i, h in enumerate(headers):
        if h.strip() in aliases:
            return i
    return None


def _label_indices(headers: list[str]) -> list[int]:
    return [i for i, h in enumerate(headers) if h.strip().lower() in ("labels", "label")]


def _cell(row: list[str], index: int | None) -> str:
    if index is None or index >= len(row):
        return ""
    return (row[index] or "").strip()


def _merge_label_cells(row: list[str], indices: list[int]) -> list[str]:
    labels: list[str] = []
    for i in indices:
        labels.extend(parse_jira_labels(_cell(row, i)))
    seen: set[str] = set()
    unique: list[str] = []
    for lb in labels:
        key = lb.lower()
        if key not in seen:
            seen.add(key)
            unique.append(lb)
    return unique


def issues_from_table(headers: list[str], data_rows: list[list[str]], config: dict) -> list[Issue]:
    columns = config.get("csv_columns", {})
    jira_cfg = config.get("jira", {})
    open_statuses = {s.lower() for s in jira_cfg.get("open_statuses", [])}
    done_statuses = {s.lower() for s in jira_cfg.get("done_statuses", [])}
    awaiting = {s.lower() for s in jira_cfg.get("awaiting_qa_statuses", [])}
    blocker_labels = set()
    for rule in config.get("go_no_go", {}).get("rules", []):
        for lb in rule.get("blocker_labels", []):
            blocker_labels.add(lb.lower())

    priority_map, platforms, areas = load_config_maps(config)

    key_i = _header_index(headers, columns.get("issue_key", ["Issue key", "Key"]))
    summary_i = _header_index(headers, columns.get("summary", ["Summary"]))
    status_i = _header_index(headers, columns.get("status", ["Status"]))
    priority_i = _header_index(headers, columns.get("priority", ["Priority"]))
    components_i = _header_index(headers, columns.get("components", ["Component/s", "Components"]))
    desc_i = _header_index(headers, columns.get("description", ["Description"]))
    fix_i = _header_index(headers, columns.get("fix_versions", ["Fix Version", "Fix Versions"]))
    label_is = _label_indices(headers)
    if not label_is:
        labels_i = _header_index(headers, columns.get("labels", ["Labels"]))
        label_is = [labels_i] if labels_i is not None else []

    issues: list[Issue] = []
    for row in data_rows:
        key = _cell(row, key_i)
        if not key:
            continue
        status = _cell(row, status_i)
        status_l = status.lower()
        if status_l in done_statuses:
            is_open = False
        elif status_l in open_statuses or status_l in awaiting:
            is_open = True
        else:
            is_open = status_l not in done_statuses

        labels = _merge_label_cells(row, label_is)
        components = parse_list_field(_cell(row, components_i))
        summary = _cell(row, summary_i)
        priority_raw = _cell(row, priority_i)
        pnorm = normalize_priority(priority_raw, priority_map)
        platform_ids, area_ids = classify_issue(
            labels, components, platforms, areas, summary=summary
        )
        labels_l = {x.lower() for x in labels}
        is_blocker = bool(blocker_labels & labels_l)
        fix_versions = parse_list_field(_cell(row, fix_i))

        issues.append(
            Issue(
                key=key,
                summary=summary,
                status=status,
                priority=priority_raw,
                priority_normalized=pnorm,
                platforms=platform_ids,
                areas=area_ids,
                labels=labels,
                components=components,
                fix_versions=fix_versions,
                description=_cell(row, desc_i),
                is_open=is_open,
                is_blocker=is_blocker,
            )
        )
    return issues


def load_issues_from_csv(csv_path: Path, config: dict) -> list[Issue]:
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        headers = next(reader, None)
        if not headers:
            return []
        return issues_from_table([h.strip() for h in headers], list(reader), config)