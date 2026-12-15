import re
from pathlib import Path

from src.models import Issue


def extract_keys_from_text(text: str, pattern: str) -> set[str]:
    return set(re.findall(pattern, text, flags=re.IGNORECASE))


def load_commit_keys(commits_path: Path, pattern: str) -> set[str]:
    if not commits_path.is_file():
        return set()
    content = commits_path.read_text(encoding="utf-8", errors="replace")
    return extract_keys_from_text(content, pattern)


def verification_gaps(
    issues: list[Issue],
    commit_keys: set[str],
    flag_statuses: list[str],
) -> list[Issue]:
    if not commit_keys:
        return []
    status_set = {s.lower() for s in flag_statuses}
    gaps: list[Issue] = []
    for issue in issues:
        if issue.key.upper() not in {k.upper() for k in commit_keys}:
            continue
        if issue.status.lower() in status_set:
            gaps.append(issue)
    return gaps