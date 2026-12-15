from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from release_readiness.config import Settings
from release_readiness.outputs import (
    load_slack_webhook_from_env,
    post_slack_webhook,
    write_json,
    write_markdown,
)
from release_readiness.pipeline import run_pipeline


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = _parse(argv)
    console = Console()
    settings = Settings()
    fix_version = args.fix_version or settings.jira_fix_version or "2026.12.1"

    try:
        bundle = run_pipeline(
            settings,
            fix_version,
            demo=args.demo,
            use_llm=not args.no_llm,
        )
    except Exception as exc:  # noqa: BLE001 — CLI surface
        console.print(f"[red]Run failed:[/red] {exc}")
        return 1

    out_dir = Path(args.output_dir)
    md_path = out_dir / f"release-readiness-{fix_version.replace('/', '-')}.md"
    json_path = out_dir / f"release-readiness-{fix_version.replace('/', '-')}.json"
    write_markdown(md_path, bundle.markdown)
    write_json(
        json_path,
        {
            "decision": bundle.decision.model_dump(),
            "evidence": bundle.evidence.model_dump(),
            "narrative_source": bundle.narrative_source,
        },
    )

    console.print(
        Panel.fit(
            f"[bold]{bundle.decision.verdict.value}[/bold]\n"
            f"Open: {bundle.decision.open_count} | "
            f"Blockers: {bundle.decision.blocking_count} | "
            f"Unverified fixes: {bundle.decision.unverified_fix_count}\n"
            f"Report: {md_path}",
            title="Release readiness",
        )
    )

    if args.print_report:
        console.print(bundle.markdown)

    webhook = args.slack_webhook or load_slack_webhook_from_env()
    if webhook:
        try:
            post_slack_webhook(webhook, bundle.markdown, bundle.decision.verdict.value)
            console.print("[green]Posted summary to Slack webhook.[/green]")
        except Exception as exc:  # noqa: BLE001
            console.print(f"[yellow]Slack post failed:[/yellow] {exc}")

    return 0


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smart TV release readiness & regression summarizer (Jira + Git + CrewAI).",
    )
    parser.add_argument("--fix-version", help="Jira fixVersion name (e.g. 2026.12.1)")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Use bundled fixtures instead of live Jira/GitHub APIs (recommended for PM demo).",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Skip CrewAI narrative; deterministic Markdown only.",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        default="reports",
        help="Directory for Markdown and JSON outputs (default: reports/)",
    )
    parser.add_argument(
        "--print-report",
        action="store_true",
        help="Print full Markdown report to stdout.",
    )
    parser.add_argument(
        "--slack-webhook",
        help="Slack incoming webhook URL (optional; or set SLACK_WEBHOOK_URL)",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(main())