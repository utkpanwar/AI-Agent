from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    jira_base_url: str = ""
    jira_email: str = ""
    jira_api_token: str = ""
    jira_project_key: str = "STV"
    jira_fix_version: str = ""

    github_token: str = ""
    github_repo: str = ""
    github_default_branch: str = "main"
    github_lookback_days: int = 14

    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    openai_model_name: str = Field(default="gpt-4o-mini", validation_alias="OPENAI_MODEL_NAME")

    blocking_severities: str = "Blocker,Critical,P0,P1"

    def blocking_severity_set(self) -> set[str]:
        return {s.strip().lower() for s in self.blocking_severities.split(",") if s.strip()}

    def jira_configured(self) -> bool:
        return bool(self.jira_base_url and self.jira_email and self.jira_api_token)

    def github_configured(self) -> bool:
        return bool(self.github_token and self.github_repo)


FUNCTIONAL_AREAS = (
    "Live Playback",
    "EPG",
    "Login/OTP",
    "Concurrency",
    "Other",
)

PLATFORM_LABELS = (
    "Android TV",
    "Tizen",
    "webOS",
    "Shared",
    "Unknown",
)