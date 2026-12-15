# PM demo script — Release Readiness (Go / No-Go)

**Duration:** 8–10 minutes  
**Audience:** PM / Engineering manager  
**Goal:** One-click view of ship readiness for **LIT 2.0 LS Stage** without manual Jira chasing.

---

## Before the meeting (you)

- [ ] Python installed; `pip install -r requirements.txt` once
- [ ] `data/AI_Go_No_GO.xlsx` (or latest export) on laptop
- [ ] Open `config.yaml` → confirm `release_label: LIT2.0_LS_Stage`
- [ ] Pre-run: `python main.py --mode file` → open `reports/release-readiness.md`
- [ ] Browser tab: [Workbench dashboard](https://workbench.tataplay.com/issues/?jql=status%20!%3D%20%20Closed%20AND%20labels%20%3D%20LIT2.0_LS_Stage) (optional, VPN)

---

## 1. Hook (1 min)

**Say:**  
*"Before every release we ask: Are we good to ship? Today I'll show an agent that pulls our stage backlog, applies our agreed Go/No-Go rules, and produces an executive report in under a minute — no VPN required for the demo if we use a Workbench export."*

---

## 2. Problem (1 min)

**Say:**  
*"PMs and QA spend hours in Workbench filtering by label, checking Critical items in Dev Completed / In Dev, and reconciling with Git. This tool automates that into a single Markdown report with a clear GO or NO-GO."*

**Show:** Workbench dashboard (same JQL as `config.yaml`) — *optional if VPN up.*

---

## 3. Policy is explicit (2 min)

**Open:** `config.yaml` → scroll to `go_no_go`.

**Say:**  
*"Ship criteria live in config — PM owns this, not hard-coded. Current rule: **NO-GO** only when **Blocker or Critical** AND status is **Dev Completed, In QA, RFQA, In Dev, or Reopened**. Critical in 'To be Picked' alone does not block — we can tighten that in one edit if product wants."*

**Point at:** `release.release_label`, `dashboard_url`.

---

## 4. Live run (3 min)

**Terminal:**

```powershell
cd Go-No-Go
python main.py --mode file --input data\AI_Go_No_GO.xlsx
```

**Say while it runs:**  
*"Input is our Workbench CSV or Excel export. Same logic works live against Jira when VPN and API token are in `.env`."*

**Open:** `reports/release-readiness.md`

**Walk through:**

1. **Decision** — NO-GO / GO at the top  
2. **Failed criteria** — which issues triggered  
3. **NO-GO triggers table** — key, priority, status, summary  
4. **Platform / area breakdown** — LG-Samsung vs CMS from summaries  
5. **Verification gaps** (optional) — `python main.py --mode file --commits data\sample_commits.txt`

**Say:**  
*"On this snapshot we get NO-GO with 7 Critical items in Dev Completed or Dev In Progress — the exact cases we said should block confidence to ship."*

---

## 5. Roadmap (1 min)

| Phase | What |
|-------|------|
| **Now** | File export + Go/No-Go report |
| **Next** | Live Jira on VPN (`python main.py --mode live`) |
| **Later** | Slack/Confluence post, scheduled pre-release job |

**Say:**  
*"This does not replace QA sign-off; it replaces status meetings and spreadsheet triage."*

---

## 6. Q&A cheat sheet

| Question | Answer |
|----------|--------|
| Need VPN every time? | No — use export. Live mode needs VPN + token once in `.env`. |
| Who updates rules? | PM/QA edit `config.yaml`; no code change. |
| Wrong platform grouping? | Tune `platforms` / `functional_areas` in config. |
| Duplicate finder? | Separate agent; this one is release readiness. |

---

## Close (30 sec)

**Say:**  
*"Next step: align on whether Critical in Grooming Required should also NO-GO, then wire live Jira for weekly runs before LS Stage cuts."*