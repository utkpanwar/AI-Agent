from __future__ import annotations

from datetime import datetime, timedelta, timezone

from github import Auth, Github
from github.GithubException import GithubException

from release_readiness.classify import extract_issue_keys
from release_readiness.config import Settings
from release_readiness.models import CommitMatch


class GitHubCommitClient:
    def __init__(self, settings: Settings) -> None:
        self._s = settings
        self._gh = Github(auth=Auth.Token(settings.github_token))

    def fetch_recent_commits(self) -> list[CommitMatch]:
        repo = self._gh.get_repo(self._s.github_repo)
        since = datetime.now(timezone.utc) - timedelta(days=self._s.github_lookback_days)
        try:
            commits = repo.get_commits(sha=self._s.github_default_branch, since=since)
        except GithubException as exc:
            raise RuntimeError(f"GitHub commit fetch failed: {exc.data}") from exc

        out: list[CommitMatch] = []
        for c in commits:
            msg = c.commit.message or ""
            author = ""
            if c.commit.author:
                author = c.commit.author.name or c.commit.author.email or ""
            date_iso = ""
            if c.commit.author and c.commit.author.date:
                date_iso = c.commit.author.date.replace(tzinfo=timezone.utc).isoformat()
            out.append(
                CommitMatch(
                    sha=c.sha[:12],
                    message=msg.splitlines()[0] if msg else "",
                    author=author,
                    date_iso=date_iso,
                    issue_keys=extract_issue_keys(msg),
                    url=c.html_url,
                )
            )
        return out