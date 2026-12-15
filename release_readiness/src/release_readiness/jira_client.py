from __future__ import annotations

from typing import Any

import requests

from release_readiness.classify import infer_functional_area, infer_platform, normalize_severity
from release_readiness.config import Settings
from release_readiness.models import JiraIssue


class JiraClient:
    def __init__(self, settings: Settings) -> None:
        self._s = settings
        self._session = requests.Session()
        self._session.auth = (settings.jira_email, settings.jira_api_token)
        self._session.headers.update({"Accept": "application/json"})

    def fetch_open_for_fix_version(self, fix_version: str) -> list[JiraIssue]:
        jql = (
            f'project = "{self._s.jira_project_key}" '
            f'AND fixVersion = "{fix_version}" '
            f"AND statusCategory != Done "
            f"ORDER BY priority DESC, updated DESC"
        )
        fields = [
            "summary",
            "status",
            "priority",
            "labels",
            "fixVersions",
            "components",
            "customfield_10016",  # common "Severity" slot; may vary per site
        ]
        issues: list[JiraIssue] = []
        start_at = 0
        page_size = 50
        while True:
            payload = self._get(
                "/rest/api/3/search",
                params={
                    "jql": jql,
                    "startAt": start_at,
                    "maxResults": page_size,
                    "fields": ",".join(fields),
                },
            )
            batch = payload.get("issues") or []
            for raw in batch:
                issues.append(self._map_issue(raw))
            if start_at + len(batch) >= int(payload.get("total", 0)):
                break
            start_at += len(batch)
        return issues

    def _map_issue(self, raw: dict[str, Any]) -> JiraIssue:
        key = raw["key"]
        fields = raw.get("fields") or {}
        summary = fields.get("summary") or ""
        status = (fields.get("status") or {}).get("name") or "Unknown"
        priority = (fields.get("priority") or {}).get("name") or "Unknown"
        labels = list(fields.get("labels") or [])
        components = [c.get("name", "") for c in (fields.get("components") or [])]
        fix_versions = [v.get("name", "") for v in (fields.get("fixVersions") or [])]
        custom_severity = fields.get("customfield_10016")
        if isinstance(custom_severity, dict):
            custom_severity = custom_severity.get("value") or custom_severity.get("name")
        severity = normalize_severity(priority, str(custom_severity) if custom_severity else None)
        platform = infer_platform(f"{summary} {' '.join(labels)}", labels)
        functional_area = infer_functional_area(summary, components)
        base = self._s.jira_base_url.rstrip("/")
        return JiraIssue(
            key=key,
            summary=summary,
            status=status,
            priority=priority,
            severity=severity,
            platform=platform,
            functional_area=functional_area,
            fix_versions=fix_versions,
            labels=labels,
            url=f"{base}/browse/{key}",
        )

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self._s.jira_base_url.rstrip('/')}{path}"
        resp = self._session.get(url, params=params, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            raise ValueError("Unexpected Jira response shape")
        return data