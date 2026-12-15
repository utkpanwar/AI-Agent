# Go / No-Go

**Tata Play Smart TV (LIT)** — release readiness from Workbench / Jira: grouped by platform and area, with configurable **GO** or **NO-GO** rules.

**Output:** `reports/release-readiness.md`

| Doc | Purpose |
|-----|---------|
| [ACCESS_REQUIRED.md](ACCESS_REQUIRED.md) | VPN, token, exports |
| [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | PM demo walkthrough |

**Location in repo:** [`Go-No-Go/`](Go-No-Go/)

---

## Quick start (no VPN)

```powershell
cd Go-No-Go
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py --mode file --input data\AI_Go_No_GO.xlsx
```

Outputs `reports\release-readiness.md`, `reports\release-readiness.html` (pie charts + tables), and `reports\release-readiness.xml`. Chrome opens the HTML dashboard and XML on success. Use `--no-open-browser` to skip.

Workbench scope: label **`LIT2.0_LS_Stage`** (`config.yaml`). Inputs: **`.csv`** or **`.xlsx`**.

---

## Live Jira (VPN + `.env`)

```powershell
copy .env.example .env
python main.py --mode live
```

---

## Tests

```powershell
pip install pytest
python -m pytest tests/ -q
```

---

## Layout

| Path | Role |
|------|------|
| `config.yaml` | Release scope, Go/No-Go policy, platform/area mapping |
| `main.py` | CLI |
| `src/` | Load, rules, report |
| `data/` | Workbench exports (sensitive → see `.gitignore`) |
| `reports/` | Generated Markdown |