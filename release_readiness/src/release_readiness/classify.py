from __future__ import annotations

import re

from release_readiness.config import FUNCTIONAL_AREAS, PLATFORM_LABELS

_PLATFORM_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Android TV", re.compile(r"android\s*tv|androidtv|atv", re.I)),
    ("Tizen", re.compile(r"tizen|\.wgt\b", re.I)),
    ("webOS", re.compile(r"web\s*os|webos|lg\s*tv", re.I)),
]

_AREA_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Live Playback", re.compile(r"live\s*play|playback|streaming|buffer|stall", re.I)),
    ("EPG", re.compile(r"\bepg\b|guide|grid", re.I)),
    ("Login/OTP", re.compile(r"login|otp|auth|sign\s*in|sso", re.I)),
    ("Concurrency", re.compile(r"concurr|simultaneous|device\s*limit|kick", re.I)),
]

_ISSUE_KEY_RE = re.compile(r"\b([A-Z][A-Z0-9]+-\d+)\b")


def infer_platform(text: str, labels: list[str] | None = None) -> str:
    blob = text
    if labels:
        blob = f"{blob} {' '.join(labels)}"
    hits = [name for name, pat in _PLATFORM_PATTERNS if pat.search(blob)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        return "Shared"
    return "Unknown"


def infer_functional_area(summary: str, components: list[str] | None = None) -> str:
    blob = summary
    if components:
        blob = f"{blob} {' '.join(components)}"
    for name, pat in _AREA_PATTERNS:
        if pat.search(blob):
            return name
    return "Other"


def extract_issue_keys(text: str) -> list[str]:
    return sorted(set(_ISSUE_KEY_RE.findall(text or "")))


def normalize_severity(priority: str, custom_severity: str | None = None) -> str:
    if custom_severity and custom_severity.strip():
        return custom_severity.strip()
    return (priority or "Unknown").strip() or "Unknown"


def is_blocking_severity(severity: str, blocking: set[str]) -> bool:
    return severity.strip().lower() in blocking


def platform_sort_key(platform: str) -> int:
    order = {p: i for i, p in enumerate(PLATFORM_LABELS)}
    return order.get(platform, len(PLATFORM_LABELS))


def area_sort_key(area: str) -> int:
    order = {a: i for i, a in enumerate(FUNCTIONAL_AREAS)}
    return order.get(area, len(FUNCTIONAL_AREAS))