from __future__ import annotations

import json
from pathlib import Path

import requests

def write_markdown(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def post_slack_webhook(webhook_url: str, markdown: str, verdict: str) -> None:
    """Post a short summary + snippet to Slack incoming webhook."""
    preview = markdown if len(markdown) < 2800 else markdown[:2800] + "\n…(truncated)"
    body = {
        "text": f"Smart TV release readiness — *{verdict}*",
        "blocks": [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Release readiness:* `{verdict}`"},
            },
            {"type": "section", "text": {"type": "mrkdwn", "text": f"```{preview}```"}},
        ],
    }
    resp = requests.post(webhook_url, json=body, timeout=30)
    resp.raise_for_status()


def load_slack_webhook_from_env() -> str | None:
    import os

    return os.environ.get("SLACK_WEBHOOK_URL") or None