#!/usr/bin/env python3
"""CLI: Go/No-Go release readiness report from Jira CSV export or live Jira API."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.csv_loader import load_issues_from_csv  # noqa: E402
from src.xlsx_loader import load_issues_from_xlsx  # noqa: E402
from src.git_matcher import load_commit_keys, verification_gaps  # noqa: E402
from src.grouper import filter_by_release_scope, open_issues  # noqa: E402
from src.jira_client import client_from_env  # noqa: E402
from src.browser import open_files_in_chrome  # noqa: E402
from src.html_report import build_html_report  # noqa: E402
from src.report import build_markdown_report, optional_executive_blurb  # noqa: E402
from src.rules import evaluate_go_no_go  # noqa: E402
from src.xml_report import build_xml_report  # noqa: E402

DEFAULT_INPUT = ROOT / "data" / "AI_Go_No_GO.xlsx"
DEFAULT_MD_OUTPUT = ROOT / "reports" / "release-readiness.md"
DEFAULT_XML_OUTPUT = ROOT / "reports" / "release-readiness.xml"
DEFAULT_HTML_OUTPUT = ROOT / "reports" / "release-readiness.html"


def load_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_jql(config: dict, jql_override: str = "") -> str:
    if jql_override.strip():
        return jql_override.strip()
    release = config.get("release", {}) or {}
    if release.get("jql"):
        return release["jql"]
    project_key = config.get("jira", {}).get("project_key", "")
    fix_version = release.get("fix_version", "")
    if project_key and fix_version:
        return (
            f'project = "{project_key}" AND fixVersion = "{fix_version}" '
            f"ORDER BY priority DESC, updated DESC"
        )
    raise ValueError("Set release.jql in config.yaml or pass --jql for live mode")


def main() -> int:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Smart TV release Go/No-Go report")
    parser.add_argument(
        "--mode",
        choices=("file", "live"),
        default="file",
        help="file=CSV export (no VPN); live=Jira REST API (VPN required)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "config.yaml",
        help="Path to config.yaml",
    )
    parser.add_argument(
        "--input",
        "--csv",
        dest="input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Workbench CSV or XLSX export (file mode)",
    )
    parser.add_argument(
        "--fix-version",
        type=str,
        default="",
        help="Override release.fix_version in config (fix_version scope mode)",
    )
    parser.add_argument(
        "--release-label",
        type=str,
        default="",
        help="Override release.release_label (label scope mode)",
    )
    parser.add_argument("--jql", type=str, default="", help="Override JQL for live mode")
    parser.add_argument(
        "--commits",
        type=Path,
        default=None,
        help="Optional git log file for verification-gap analysis",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_MD_OUTPUT,
        help="Output Markdown path",
    )
    parser.add_argument(
        "--output-xml",
        type=Path,
        default=DEFAULT_XML_OUTPUT,
        help="Output XML report path",
    )
    parser.add_argument(
        "--output-html",
        type=Path,
        default=DEFAULT_HTML_OUTPUT,
        help="Graphical HTML report (pie charts and tables)",
    )
    parser.add_argument(
        "--no-open-browser",
        action="store_true",
        help="Do not open HTML/XML reports in Chrome after a successful run",
    )
    parser.add_argument("--llm-summary", action="store_true", help="Optional OpenAI bullets")
    args = parser.parse_args()

    config = load_config(args.config)
    release_cfg = config.setdefault("release", {})
    if args.fix_version:
        release_cfg["fix_version"] = args.fix_version
    if args.release_label:
        release_cfg["release_label"] = args.release_label
    release_title = release_cfg.get("name") or release_cfg.get("release_label") or release_cfg.get(
        "fix_version", "Release"
    )

    if args.mode == "file":
        if not args.input.is_file():
            print(f"Input file not found: {args.input}", file=sys.stderr)
            return 1
        suffix = args.input.suffix.lower()
        if suffix == ".xlsx":
            all_issues = load_issues_from_xlsx(args.input, config)
        elif suffix == ".csv":
            all_issues = load_issues_from_csv(args.input, config)
        else:
            print("Supported file types: .csv, .xlsx", file=sys.stderr)
            return 1
        jira_base = ""
    else:
        client = client_from_env(config)
        jql = build_jql(config, args.jql)
        raw = client.search_issues(jql)
        all_issues = client.to_issues(raw, config)
        jira_base = client.base_url

    scoped = filter_by_release_scope(all_issues, config)
    open_list = open_issues(scoped)
    go_no_go = evaluate_go_no_go(open_list, config)

    vg_cfg = config.get("verification_gap", {})
    pattern = vg_cfg.get("jira_key_pattern", r"[A-Z][A-Z0-9]+-\d+")
    commits_path = args.commits or (ROOT / "data" / "sample_commits.txt")
    commit_keys = load_commit_keys(commits_path, pattern)
    gaps = verification_gaps(
        scoped,
        commit_keys,
        vg_cfg.get("flag_statuses", []),
    )

    md = build_markdown_report(
        config,
        release_title,
        open_list,
        scoped,
        go_no_go,
        gaps,
        jira_base_url=jira_base,
    )
    if args.llm_summary:
        md = optional_executive_blurb(md)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(md, encoding="utf-8")

    xml = build_xml_report(
        config,
        release_title,
        open_list,
        scoped,
        go_no_go,
        gaps,
        jira_base_url=jira_base,
    )
    args.output_xml.write_text(xml, encoding="utf-8")

    html_doc = build_html_report(
        config,
        release_title,
        open_list,
        scoped,
        go_no_go,
        gaps,
        jira_base_url=jira_base,
        xml_filename=args.output_xml.name,
    )
    args.output_html.write_text(html_doc, encoding="utf-8")

    print(f"Decision: {go_no_go.decision}")
    print(f"Report: {args.output}")
    print(f"HTML report: {args.output_html}")
    print(f"XML report: {args.output_xml}")

    if not args.no_open_browser:
        opened = open_files_in_chrome([args.output_html, args.output_xml])
        if opened >= 2:
            print("Opened HTML dashboard and XML report in Chrome.")
        elif opened == 1:
            print("Opened one report in Chrome (check paths for missing file).", file=sys.stderr)
        else:
            print("Could not open Chrome; report paths printed above.", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())