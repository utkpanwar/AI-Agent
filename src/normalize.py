def parse_list_field(value: str) -> list[str]:
    if not value or not value.strip():
        return []
    parts = []
    for chunk in value.replace(";", ",").split(","):
        p = chunk.strip()
        if p:
            parts.append(p)
    return parts


def parse_jira_labels(value: str) -> list[str]:
    """Jira CSV exports labels as space-separated tokens in one cell."""
    if not value or not value.strip():
        return []
    if "," in value or ";" in value:
        return parse_list_field(value)
    return [p.strip() for p in value.split() if p.strip()]


def normalize_priority(raw: str, priority_map: dict[str, str]) -> str:
    key = (raw or "").strip().lower()
    if not key:
        return "P?"
    if key.upper().startswith("P") and len(key) <= 3:
        return key.upper()
    return priority_map.get(key, raw or "P?")


def load_config_maps(config: dict):
    priority_map = {k.lower(): v for k, v in config.get("priority_map", {}).items()}
    platforms = config.get("platforms", [])
    areas = config.get("functional_areas", [])
    return priority_map, platforms, areas


def _match_tokens(
    labels: list[str],
    components: list[str],
    match_labels: list[str],
    match_components: list[str],
    summary: str = "",
    match_summary: list[str] | None = None,
) -> bool:
    labels_l = [x.lower() for x in labels]
    components_l = [x.lower() for x in components]
    summary_l = (summary or "").lower()
    for m in match_labels:
        m = m.lower()
        if any(m in lbl for lbl in labels_l):
            return True
    for m in match_components:
        m = m.lower()
        if any(m == comp or m in comp for comp in components_l):
            return True
    for m in match_summary or []:
        m = m.lower()
        if m and m in summary_l:
            return True
    return False


def classify_issue(
    labels,
    components,
    platform_cfg,
    area_cfg,
    summary: str = "",
) -> tuple[list[str], list[str]]:
    platform_ids: list[str] = []
    for p in platform_cfg:
        if _match_tokens(
            labels,
            components,
            p.get("match_labels", []),
            p.get("match_components", []),
            summary=summary,
            match_summary=p.get("match_summary", []),
        ):
            platform_ids.append(p["id"])

    area_ids: list[str] = []
    for a in area_cfg:
        if _match_tokens(
            labels,
            components,
            a.get("match_labels", []),
            a.get("match_components", []),
            summary=summary,
            match_summary=a.get("match_summary", []),
        ):
            area_ids.append(a["id"])

    if not platform_ids:
        platform_ids = ["unassigned"]
    if not area_ids:
        area_ids = ["other"]
    return platform_ids, area_ids