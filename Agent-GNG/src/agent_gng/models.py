from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Verdict(str, Enum):
    GO = "GO"
    GO_WITH_RISKS = "GO WITH RISKS"
    NO_GO = "NO-GO"


class JiraIssue(BaseModel):
    key: str
    summary: str
    status: str
    priority: str = "Unknown"
    severity: str = "Unknown"
    platform: str = "Unknown"
    functional_area: str = "Other"
    fix_versions: list[str] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)
    qa_status: str | None = None
    url: str | None = None


class CommitMatch(BaseModel):
    sha: str
    message: str
    author: str
    date_iso: str
    issue_keys: list[str] = Field(default_factory=list)
    url: str | None = None


class UnverifiedFix(BaseModel):
    issue: JiraIssue
    commits: list[CommitMatch]
    reason: str


class ReleaseEvidence(BaseModel):
    fix_version: str
    generated_at_iso: str
    issues: list[JiraIssue]
    commits: list[CommitMatch]
    unverified_fixes: list[UnverifiedFix] = Field(default_factory=list)
    blocking_issue_keys: list[str] = Field(default_factory=list)


class GoNoGoDecision(BaseModel):
    verdict: Verdict
    rationale: list[str]
    blocking_count: int
    open_count: int
    unverified_fix_count: int


class ReportBundle(BaseModel):
    evidence: ReleaseEvidence
    decision: GoNoGoDecision
    markdown: str
    narrative_source: Literal["crewai", "deterministic"] = "deterministic"