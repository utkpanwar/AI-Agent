# Access & inputs required from you

The implementation lives in this folder. **You only need the items below** to go from demo → real release.

## Required once (configuration)

| # | What | Who | Example |
|---|------|-----|---------|
| 1 | **Release scope** (label or Fix Version) | PM/QA | Label `LIT2.0_LS_Stage` (configured in `config.yaml`) |
| 2 | **Jira project key** | QA | `SMART` |
| 3 | **Go/No-Go rules** approval | PM | edit `config.yaml` → `go_no_go.rules` |
| 4 | **Platform labels/components** mapping | QA | edit `config.yaml` → `platforms` |
| 5 | **Functional areas** mapping | QA | edit `config.yaml` → `functional_areas` |
| 6 | **Status names** (open / done / awaiting QA) | QA | edit `config.yaml` → `jira` |

No code changes needed if mappings are correct in `config.yaml`.

## Required for offline mode (no VPN, no token)

| # | What | How |
|---|------|-----|
| 7 | **Jira CSV export** for the release | VPN → open [LIT2.0 LS Stage dashboard](https://workbench.tataplay.com/issues/?jql=status%20!%3D%20%20Closed%20AND%20labels%20%3D%20LIT2.0_LS_Stage) → Export CSV → `data/release_bugs.csv` |
| 8 | Optional **git log** | `git log --oneline --since="YYYY-MM-DD" > data/commits.txt` |

Run:

```bash
python main.py --mode file --csv data/release_bugs.csv --fix-version "YOUR_VERSION"
```

## Required for live Jira mode (VPN session)

| # | What | Notes |
|---|------|--------|
| 9 | **Corporate VPN** | Must be connected |
| 10 | **Jira read-only API token** | [Atlassian API tokens](https://id.atlassian.com/manage-profile/security/api-tokens) |
| 11 | **`.env` file** | Copy `.env.example` → `.env`; fill `JIRA_URL`, `JIRA_EMAIL`, `JIRA_TOKEN` |

**Token:** set once in `.env` — not pasted every run. Refresh only when expired/rotated.

Run:

```bash
python main.py --mode live --fix-version "YOUR_VERSION"
```

## Optional

| Item | Purpose |
|------|---------|
| `OPENAI_API_KEY` | `--llm-summary` for PM bullets |
| GitHub/GitLab PAT | Not needed; use `git log` file instead |

## Not required

- Jira **write** access
- Admin rights
- CrewAI/cloud deploy for demo
- Token on every run (only when using live mode + valid `.env`)

## What to send your lead (copy-paste)

```
Project key: ________
Fix Version: ________
CSV export attached: yes/no
VPN live test done: yes/no
config.yaml updated for our labels: yes/no
```