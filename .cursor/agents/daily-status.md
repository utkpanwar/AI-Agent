---
name: daily-status
description: >-
  Daily status — run LIT Go/No-Go release readiness at 8 PM, email HTML/Markdown
  summary to the team via Gmail SMTP. Use for scheduled sends, recipient updates,
  and troubleshooting daily_status_email.py or the Daily status automation.
model: inherit
---

# Daily status

Send the **Go-No-Go release readiness** report to your team **every day at 8 PM** via **Gmail**.

## One-shot (manual test)

From `Go-No-Go/`:

```powershell
.\.venv\Scripts\python.exe main.py --mode file --no-open-browser
.\.venv\Scripts\python.exe scripts\daily_status_email.py
```

## Environment (`.env` — never commit)

| Variable | Purpose |
|----------|---------|
| `GMAIL_USER` | Your Gmail address (sender) |
| `GMAIL_APP_PASSWORD` | Google [App Password](https://myaccount.google.com/apppasswords) (not your login password) |
| `STATUS_EMAIL_TO` | Comma-separated team addresses |
| `STATUS_EMAIL_CC` | Optional CC |
| `STATUS_EMAIL_SUBJECT_PREFIX` | Optional; default `LIT Daily Status` |

Optional: `JIRA_*` for `--mode live` when VPN is on.

## Scheduled runs

1. **Cursor Automation** named **Daily status** — cron **8:00 PM** daily; cloud agent runs report + email script (set secrets in automation environment).
2. **Windows Task Scheduler** (best with VPN/local export): run `scripts\register_daily_task.ps1` once on your laptop.

## Input data

- **File mode:** refresh `data/workbench_release_bugs.xlsx` (or point `--input` at Downloads export).
- **Live mode:** VPN + Jira token in `.env`.

## Email contents

- Subject: `{prefix} — GO|NO-GO — {date}`
- Body: short summary + **HTML report** attached (`release-readiness.html`) and **Markdown** (`release-readiness.md`).

## Failures

- Gmail blocks login → use App Password, enable 2FA on Google account.
- Empty report → check input file path or Jira/VPN for live mode.
- Cloud automation empty data → export not on repo; use local scheduled task or live Jira secrets on the automation.