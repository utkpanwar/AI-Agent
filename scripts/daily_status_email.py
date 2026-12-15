#!/usr/bin/env python3
"""Email the latest Go/No-Go HTML and Markdown reports to the team via Gmail SMTP."""

from __future__ import annotations

import os
import smtplib
import sys
from datetime import datetime, timezone
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
HTML_REPORT = REPORTS / "release-readiness.html"
MD_REPORT = REPORTS / "release-readiness.md"


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        print(f"Missing {name} in .env", file=sys.stderr)
        sys.exit(1)
    return value


def _parse_recipients(raw: str) -> list[str]:
    return [part.strip() for part in raw.replace(";", ",").split(",") if part.strip()]


def _decision_from_md(md_text: str) -> str:
    for line in md_text.splitlines():
        if "Decision:" in line and "**" in line:
            return line.split("**")[1].strip() if line.count("**") >= 2 else "UNKNOWN"
    return "UNKNOWN"


def _summary_blurb(md_text: str) -> str:
    lines = md_text.splitlines()
    keep: list[str] = []
    for line in lines[:35]:
        if line.startswith("#") or line.startswith("|") or line.startswith("---"):
            continue
        stripped = line.strip()
        if stripped:
            keep.append(stripped)
    return "\n".join(keep[:12]) or "See attached release readiness report."


def send_status_email() -> None:
    load_dotenv(ROOT / ".env")

    if not HTML_REPORT.is_file() or not MD_REPORT.is_file():
        print(
            "Reports not found. Run: python main.py --mode file --no-open-browser",
            file=sys.stderr,
        )
        sys.exit(1)

    gmail_user = _require_env("GMAIL_USER")
    app_password = _require_env("GMAIL_APP_PASSWORD")
    to_addrs = _parse_recipients(_require_env("STATUS_EMAIL_TO"))
    cc_addrs = _parse_recipients(os.environ.get("STATUS_EMAIL_CC", ""))

    prefix = os.environ.get("STATUS_EMAIL_SUBJECT_PREFIX", "LIT Daily Status").strip()
    md_text = MD_REPORT.read_text(encoding="utf-8")
    decision = _decision_from_md(md_text)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    subject = f"{prefix} — {decision} — {today}"

    plain = (
        f"LIT release readiness — decision: {decision}\n\n"
        f"{_summary_blurb(md_text)}\n\n"
        "HTML dashboard and Markdown report are attached.\n"
    )

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = ", ".join(to_addrs)
    if cc_addrs:
        msg["Cc"] = ", ".join(cc_addrs)

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(plain, "plain", "utf-8"))
    html_body = HTML_REPORT.read_text(encoding="utf-8")
    alt.attach(MIMEText(html_body, "html", "utf-8"))
    msg.attach(alt)

    for path, mime in ((HTML_REPORT, "text/html"), (MD_REPORT, "text/markdown")):
        part = MIMEApplication(path.read_bytes(), Name=path.name)
        part["Content-Disposition"] = f'attachment; filename="{path.name}"'
        msg.attach(part)

    recipients = to_addrs + cc_addrs
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as smtp:
        smtp.login(gmail_user, app_password)
        smtp.sendmail(gmail_user, recipients, msg.as_string())

    print(f"Sent daily status to {', '.join(recipients)} — {subject}")


if __name__ == "__main__":
    send_status_email()