from dataclasses import dataclass, field


@dataclass
class Issue:
    key: str
    summary: str
    status: str
    priority: str
    priority_normalized: str
    platforms: list[str]
    areas: list[str]
    labels: list[str]
    components: list[str]
    fix_versions: list[str]
    description: str = ""
    is_open: bool = True
    is_blocker: bool = False

    def jira_browse_url(self, base_url: str) -> str:
        base = base_url.rstrip("/")
        return f"{base}/browse/{self.key}"


@dataclass
class GoNoGoResult:
    decision: str  # GO | NO-GO
    failed_rules: list[str] = field(default_factory=list)
    passed_rules: list[str] = field(default_factory=list)
    trigger_issues: list[Issue] = field(default_factory=list)