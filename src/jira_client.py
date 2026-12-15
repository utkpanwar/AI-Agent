import os
from typing import Any

import requests

from src.models import Issue
from src.normalize import classify_issue, load_config_maps, normalize_priority, parse_list_field


class JiraClient:
    def __init__(self, base_url: str, email: str, api_token: str, api_version: int = 2):
        self.base_url = base_url.rstrip("/")
        self.api_version = api_version
        self.session = requests.Session()
        self.session.auth = (email, api_token)
        self.session.headers.update({"Accept": "application/json"})

    def search_issues(self, jql: str, max_results: int = 500) -> list[dict[str, Any]]:
        issues: list[dict[str, Any]] = []
        start_at = 0
        page_size = 100
        while start_at < max_results:
            resp = self.session.get(
                f"{self.base_url}/rest/api/{self.api_version}/search",
                params={
                    "jql": jql,
                    "startAt": start_at,
                    "maxResults": min(page_size, max_results - start_at),
                    "fields": "summary,status,priority,labels,components,fixVersions,description",
                },
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()
            batch = data.get("issues", [])
            issues.extend(batch)
            if start_at + len(batch) >= data.get("total", 0) or not batch:
                break
            start_at += len(batch)
        return issues

    @staticmethod
    def _field_name(obj: dict | None) -> str:
        if not obj:
            return ""
        return obj.get("name", "")

    def to_issues(self, raw_issues: list[dict[str, Any]], config: dict) -> list[Issue]:
        jira_cfg = config.get("jira", {})
        open_statuses = {s.lower() for s in jira_cfg.get("open_statuses", [])}
        done_statuses = {s.lower() for s in jira_cfg.get("done_statuses", [])}
        awaiting = {s.lower() for s in jira_cfg.get("awaiting_qa_statuses", [])}
        blocker_labels = set()
        for rule in config.get("go_no_go", {}).get("rules", []):
            for lb in rule.get("blocker_labels", []):
                blocker_labels.add(lb.lower())

        priority_map, platforms, areas = load_config_maps(config)
        result: list[Issue] = []

        for item in raw_issues:
            key = item.get("key", "")
            fields = item.get("fields") or {}
            status = self._field_name(fields.get("status"))
            status_l = status.lower()
            if status_l in done_statuses:
                is_open = False
            elif status_l in open_statuses or status_l in awaiting:
                is_open = True
            else:
                is_open = status_l not in done_statuses

            labels = fields.get("labels") or []
            components = [c.get("name", "") for c in (fields.get("components") or [])]
            priority_raw = self._field_name(fields.get("priority"))
            pnorm = normalize_priority(priority_raw, priority_map)
            summary_text = fields.get("summary") or ""
            platform_ids, area_ids = classify_issue(
                labels, components, platforms, areas, summary=summary_text
            )
            labels_l = {x.lower() for x in labels}
            fix_versions = [v.get("name", "") for v in (fields.get("fixVersions") or [])]
            desc = fields.get("description")
            if isinstance(desc, dict):
                description = str(desc)
            else:
                description = desc or ""

            result.append(
                Issue(
                    key=key,
                    summary=fields.get("summary") or "",
                    status=status,
                    priority=priority_raw,
                    priority_normalized=pnorm,
                    platforms=platform_ids,
                    areas=area_ids,
                    labels=labels,
                    components=components,
                    fix_versions=fix_versions,
                    description=description,
                    is_open=is_open,
                    is_blocker=bool(blocker_labels & labels_l),
                )
            )
        return result


def client_from_env(config: dict | None = None) -> JiraClient:
    jira_cfg = (config or {}).get("jira", {})
    base = os.environ.get("JIRA_URL", "").strip() or jira_cfg.get("base_url", "").strip()
    email = os.environ.get("JIRA_EMAIL", "").strip()
    token = os.environ.get("JIRA_TOKEN", "").strip()
    api_version = int(os.environ.get("JIRA_API_VERSION", jira_cfg.get("api_version", 2)))
    if not all([base, email, token]):
        raise ValueError(
            "Live Jira requires JIRA_URL, JIRA_EMAIL, and JIRA_TOKEN in .env"
        )
    return JiraClient(base, email, token, api_version=api_version)