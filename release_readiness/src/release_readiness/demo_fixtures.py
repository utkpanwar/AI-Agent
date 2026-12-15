from __future__ import annotations

import json
from pathlib import Path

from release_readiness.models import CommitMatch, JiraIssue

_FIXTURE_DIR = Path(__file__).resolve().parents[2] / "fixtures"


def load_demo_issues() -> list[JiraIssue]:
    raw = json.loads((_FIXTURE_DIR / "jira_open_issues.json").read_text(encoding="utf-8"))
    return [JiraIssue.model_validate(item) for item in raw]


def load_demo_commits() -> list[CommitMatch]:
    raw = json.loads((_FIXTURE_DIR / "github_commits.json").read_text(encoding="utf-8"))
    return [CommitMatch.model_validate(item) for item in raw]