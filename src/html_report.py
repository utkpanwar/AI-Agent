from __future__ import annotations

import html
import math
from datetime import datetime, timezone

from src.grouper import count_by_priority, group_by_area, group_by_platform
from src.models import GoNoGoResult, Issue

_PRIORITY_COLORS = {"P1": "#c62828", "P2": "#ef6c00", "P3": "#f9a825", "P4": "#2e7d32", "other": "#78909c"}
_PLATFORM_COLORS = ["#1565c0", "#6a1b9a", "#00838f", "#4527a0", "#558b2f", "#ad1457"]
_AREA_COLORS = ["#283593", "#00695c", "#4e342e", "#37474f", "#c2185b", "#1565c0", "#ef6c00", "#2e7d32"]


def _esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def _rag(open_p1: int, open_p2: int) -> str:
    if open_p1 > 0:
        return "RED"
    if open_p2 > 0:
        return "AMBER"
    return "GREEN"


def _rag_class(rag: str) -> str:
    return {"RED": "rag-red", "AMBER": "rag-amber", "GREEN": "rag-green"}.get(rag, "")


def _svg_pie(slices: list[tuple[str, int, str]], size: int = 220) -> str:
    total = sum(count for _, count, _ in slices if count > 0)
    if total == 0:
        return (
            f'<svg class="pie" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            f'<circle cx="{size/2}" cy="{size/2}" r="{size/2 - 12}" fill="#eceff1"/>'
            f'<text x="50%" y="50%" text-anchor="middle" dominant-baseline="middle" '
            f'font-size="12" fill="#607d8b">No data</text></svg>'
        )

    cx = cy = size / 2
    r = size / 2 - 12
    paths: list[str] = []
    start = -math.pi / 2
    for _label, count, color in slices:
        if count <= 0:
            continue
        frac = count / total
        sweep = frac * 2 * math.pi
        end = start + sweep
        x1 = cx + r * math.cos(start)
        y1 = cy + r * math.sin(start)
        x2 = cx + r * math.cos(end)
        y2 = cy + r * math.sin(end)
        large = 1 if frac > 0.5 else 0
        d = f"M {cx:.2f} {cy:.2f} L {x1:.2f} {y1:.2f} A {r:.2f} {r:.2f} 0 {large} 1 {x2:.2f} {y2:.2f} Z"
        title = _esc(f"{_label}: {count} ({frac * 100:.0f}%)")
        paths.append(f'<path d="{d}" fill="{color}"><title>{title}</title></path>')
        start = end

    return (
        f'<svg class="pie" width="{size}" height="{size}" viewBox="0 0 {size} {size}" '
        f'role="img" aria-label="Pie chart">'
        + "".join(paths)
        + "</svg>"
    )


def _legend(slices: list[tuple[str, int, str]]) -> str:
    total = sum(c for _, c, _ in slices if c > 0) or 1
    rows = []
    for label, count, color in slices:
        if count <= 0:
            continue
        pct = count / total * 100
        rows.append(
            f'<li><span class="swatch" style="background:{color}"></span>'
            f"<span>{_esc(label)}</span><strong>{count}</strong>"
            f'<span class="pct">{pct:.0f}%</span></li>'
        )
    return f'<ul class="legend">{"".join(rows)}</ul>'


def _chart_card(title: str, slices: list[tuple[str, int, str]]) -> str:
    return (
        f'<section class="card chart-card"><h3>{_esc(title)}</h3>'
        f'<div class="chart-row">{_svg_pie(slices)}{_legend(slices)}</div></section>'
    )


def _table(headers: list[str], rows: list[list[str]], extra_class: str = "") -> str:
    thead = "".join(f"<th>{_esc(h)}</th>" for h in headers)
    body_rows = []
    for row in rows:
        tds = "".join(f"<td>{cell}</td>" for cell in row)
        body_rows.append(f"<tr>{tds}</tr>")
    cls = f"data-table {extra_class}".strip()
    return f'<table class="{cls}"><thead><tr>{thead}</tr></thead><tbody>{"".join(body_rows)}</tbody></table>'


def build_html_report(
    config: dict,
    release_title: str,
    open_issues: list[Issue],
    all_scoped: list[Issue],
    go_no_go: GoNoGoResult,
    verification_gaps: list[Issue],
    jira_base_url: str = "",
    xml_filename: str = "release-readiness.xml",
) -> str:
    product = config.get("release", {}).get("product_name", "Smart TV")
    release = config.get("release", {}) or {}
    label = release.get("release_label", "")
    dashboard = release.get("dashboard_url", "")
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    platform_names = {p["id"]: p.get("display_name", p["id"]) for p in config.get("platforms", [])}
    area_names = {a["id"]: a.get("display_name", a["id"]) for a in config.get("functional_areas", [])}

    decision = go_no_go.decision
    decision_class = "decision-go" if decision == "GO" else "decision-nogo"

    pri_counts = count_by_priority(open_issues)
    pri_slices = [
        ("P1", pri_counts.get("P1", 0), _PRIORITY_COLORS["P1"]),
        ("P2", pri_counts.get("P2", 0), _PRIORITY_COLORS["P2"]),
        ("P3", pri_counts.get("P3", 0), _PRIORITY_COLORS["P3"]),
        ("P4", pri_counts.get("P4", 0), _PRIORITY_COLORS["P4"]),
    ]
    other_pri = len(open_issues) - sum(pri_counts.get(k, 0) for k in ("P1", "P2", "P3", "P4"))
    if other_pri > 0:
        pri_slices.append(("Other", other_pri, _PRIORITY_COLORS["other"]))

    by_platform = group_by_platform(open_issues)
    plat_slices: list[tuple[str, int, str]] = []
    idx = 0
    for pid in [p["id"] for p in config.get("platforms", [])]:
        n = len(by_platform.get(pid, []))
        if n:
            plat_slices.append((platform_names.get(pid, pid), n, _PLATFORM_COLORS[idx % len(_PLATFORM_COLORS)]))
            idx += 1
    unassigned = by_platform.get("unassigned", [])
    if unassigned:
        plat_slices.append(("Unassigned", len(unassigned), _PLATFORM_COLORS[idx % len(_PLATFORM_COLORS)]))

    by_area = group_by_area(open_issues)
    area_slices: list[tuple[str, int, str]] = []
    for i, aid in enumerate(sorted(by_area.keys(), key=lambda x: area_names.get(x, x))):
        n = len(by_area[aid])
        if n:
            area_slices.append((area_names.get(aid, aid), n, _AREA_COLORS[i % len(_AREA_COLORS)]))

    trigger_count = len(go_no_go.trigger_issues)
    safe_open = max(len(open_issues) - trigger_count, 0)
    policy_slices = [
        ("NO-GO triggers", trigger_count, "#c62828"),
        ("Other open", safe_open, "#43a047"),
    ]

    trigger_rows: list[list[str]] = []
    for issue in sorted(go_no_go.trigger_issues, key=lambda x: x.key):
        trigger_rows.append(
            [
                f"<code>{_esc(issue.key)}</code>",
                _esc(issue.priority),
                _esc(issue.status),
                _esc(issue.summary[:120]),
            ]
        )
    triggers_table = (
        _table(["Key", "Priority", "Status", "Summary"], trigger_rows)
        if trigger_rows
        else "<p class='muted'>No policy triggers.</p>"
    )

    platform_rows: list[list[str]] = []
    for pid in [p["id"] for p in config.get("platforms", [])]:
        plist = by_platform.get(pid, [])
        pri = count_by_priority(plist)
        p1, p2 = pri.get("P1", 0), pri.get("P2", 0)
        rag = _rag(p1, p2)
        platform_rows.append(
            [
                _esc(platform_names.get(pid, pid)),
                f'<span class="badge {_rag_class(rag)}">{rag}</span>',
                str(len(plist)),
                str(p1),
                str(p2),
            ]
        )
    if unassigned:
        pri = count_by_priority(unassigned)
        p1, p2 = pri.get("P1", 0), pri.get("P2", 0)
        rag = _rag(p1, p2)
        platform_rows.append(
            [
                "Unassigned",
                f'<span class="badge {_rag_class(rag)}">{rag}</span>',
                str(len(unassigned)),
                str(p1),
                str(p2),
            ]
        )

    area_rows: list[list[str]] = []
    for aid in sorted(by_area.keys(), key=lambda x: area_names.get(x, x)):
        alist = by_area[aid]
        pri = count_by_priority(alist)
        area_rows.append(
            [
                _esc(area_names.get(aid, aid)),
                str(len(alist)),
                str(pri.get("P1", 0)),
                str(pri.get("P2", 0)),
            ]
        )

    gap_rows: list[list[str]] = []
    for issue in verification_gaps[:30]:
        gap_rows.append([f"<code>{_esc(issue.key)}</code>", _esc(issue.status), _esc(issue.summary[:120])])

    scope_line = release_title
    if label:
        scope_line += f" (label {label})"

    dashboard_link = ""
    if dashboard:
        dashboard_link = (
            f'<p class="meta"><a href="{_esc(dashboard)}" target="_blank" rel="noopener">'
            f"Workbench dashboard</a></p>"
        )

    policy = (config.get("go_no_go", {}) or {}).get("policy_description", "")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Release Readiness — {_esc(product)}</title>
  <style>
    :root {{
      --bg: #f4f6f8;
      --card: #fff;
      --text: #1a237e;
      --muted: #546e7a;
      --border: #dde3ea;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", system-ui, sans-serif;
      background: var(--bg);
      color: #263238;
      line-height: 1.45;
    }}
    header {{
      background: linear-gradient(135deg, #1a237e, #283593);
      color: #fff;
      padding: 1.5rem 2rem 2rem;
    }}
    header h1 {{ margin: 0 0 .35rem; font-size: 1.6rem; font-weight: 600; }}
    header .meta {{ margin: .25rem 0; opacity: .92; font-size: .95rem; }}
    header a {{ color: #bbdefb; }}
    .decision-pill {{
      display: inline-block;
      margin-top: .75rem;
      padding: .45rem 1.1rem;
      border-radius: 999px;
      font-weight: 700;
      font-size: 1.1rem;
      letter-spacing: .03em;
    }}
    .decision-go {{ background: #2e7d32; color: #fff; }}
    .decision-nogo {{ background: #c62828; color: #fff; }}
    main {{ max-width: 1200px; margin: 0 auto; padding: 1.25rem 1.5rem 2.5rem; }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: .75rem;
      margin-bottom: 1.25rem;
    }}
    .stat {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: .85rem 1rem;
    }}
    .stat span {{ display: block; font-size: .8rem; color: var(--muted); text-transform: uppercase; }}
    .stat strong {{ font-size: 1.5rem; color: var(--text); }}
    .charts {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 1rem;
      margin-bottom: 1.5rem;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem 1.15rem;
      box-shadow: 0 1px 2px rgba(0,0,0,.04);
    }}
  .card h2, .card h3 {{ margin: 0 0 .75rem; font-size: 1.05rem; color: var(--text); }}
  .chart-row {{ display: flex; flex-wrap: wrap; align-items: center; gap: .75rem; }}
  .legend {{ list-style: none; margin: 0; padding: 0; flex: 1; min-width: 140px; }}
  .legend li {{
      display: grid;
      grid-template-columns: 14px 1fr auto auto;
      gap: .35rem .5rem;
      align-items: center;
      font-size: .88rem;
      margin-bottom: .35rem;
    }}
    .swatch {{ width: 12px; height: 12px; border-radius: 3px; }}
    .legend .pct {{ color: var(--muted); font-size: .8rem; }}
    .data-table {{ width: 100%; border-collapse: collapse; font-size: .9rem; }}
    .data-table th, .data-table td {{
      border-bottom: 1px solid var(--border);
      padding: .5rem .6rem;
      text-align: left;
      vertical-align: top;
    }}
    .data-table th {{ background: #eceff1; color: #37474f; font-weight: 600; }}
    .data-table tr:hover td {{ background: #fafbfc; }}
    .badge {{
      display: inline-block;
      padding: .15rem .45rem;
      border-radius: 4px;
      font-size: .75rem;
      font-weight: 700;
    }}
    .rag-red {{ background: #ffcdd2; color: #b71c1c; }}
    .rag-amber {{ background: #ffe0b2; color: #e65100; }}
    .rag-green {{ background: #c8e6c9; color: #1b5e20; }}
    .policy {{ color: #37474f; margin: 0 0 1rem; }}
    .muted {{ color: var(--muted); }}
    footer {{ margin-top: 1.5rem; font-size: .85rem; color: var(--muted); }}
    code {{ background: #eceff1; padding: .1rem .35rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <header>
    <h1>Release Readiness — {_esc(product)}</h1>
    <p class="meta"><strong>Scope:</strong> {_esc(scope_line)}</p>
    <p class="meta"><strong>Generated:</strong> {_esc(generated)}</p>
    {dashboard_link}
    <span class="decision-pill {decision_class}">Decision: {decision}</span>
  </header>
  <main>
    <div class="stats">
      <div class="stat"><span>Open in scope</span><strong>{len(open_issues)}</strong></div>
      <div class="stat"><span>Total in export</span><strong>{len(all_scoped)}</strong></div>
      <div class="stat"><span>NO-GO triggers</span><strong>{trigger_count}</strong></div>
      <div class="stat"><span>Verification gaps</span><strong>{len(verification_gaps)}</strong></div>
    </div>
    <p class="policy"><strong>Policy:</strong> {_esc(policy)}</p>
    <div class="charts">
      {_chart_card("GO / NO-GO (open issues)", policy_slices)}
      {_chart_card("Open issues by priority", pri_slices)}
      {_chart_card("Open issues by platform", plat_slices)}
      {_chart_card("Open issues by functional area", area_slices)}
    </div>
    <section class="card" style="margin-bottom:1rem;">
      <h2>NO-GO triggers</h2>
      {triggers_table}
    </section>
    <section class="card" style="margin-bottom:1rem;">
      <h2>Platform status</h2>
      {_table(["Platform", "RAG", "Open", "P1", "P2"], platform_rows)}
    </section>
    <section class="card" style="margin-bottom:1rem;">
      <h2>Functional areas (open)</h2>
      {_table(["Area", "Open", "P1", "P2"], area_rows)}
    </section>
    <section class="card">
      <h2>Verification gaps</h2>
      {
        _table(["Key", "Status", "Summary"], gap_rows)
        if gap_rows
        else "<p class='muted'>None (or no commit log provided).</p>"
      }
    </section>
    <footer>
      Automated report — confirm with QA sign-off before production release.
      Structured data: <a href="{_esc(xml_filename)}">{_esc(xml_filename)}</a>
    </footer>
  </main>
</body>
</html>
"""