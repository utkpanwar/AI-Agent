import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models import Issue
from src.rules import evaluate_go_no_go


def _base_config():
    return {
        "go_no_go": {
            "no_go_priorities": ["Blocker", "Critical"],
            "no_go_statuses": [
                "Dev Completed",
                "In QA",
                "RFQA",
                "In Dev",
                "Reopened",
                "Dev - In Progress",
                "Ready for QA",
            ],
        }
    }


def test_no_go_critical_dev_completed():
    issues = [
        Issue(
            key="LRT-1",
            summary="x",
            status="Dev Completed",
            priority="Critical",
            priority_normalized="P1",
            platforms=["tizen"],
            areas=["other"],
            labels=[],
            components=[],
            fix_versions=[],
            is_open=True,
        )
    ]
    result = evaluate_go_no_go(issues, _base_config())
    assert result.decision == "NO-GO"
    assert len(result.trigger_issues) == 1


def test_go_critical_to_be_picked():
    issues = [
        Issue(
            key="LRT-2",
            summary="x",
            status="To be Picked",
            priority="Critical",
            priority_normalized="P1",
            platforms=["tizen"],
            areas=["other"],
            labels=[],
            components=[],
            fix_versions=[],
            is_open=True,
        )
    ]
    result = evaluate_go_no_go(issues, _base_config())
    assert result.decision == "GO"


def test_go_high_dev_completed():
    issues = [
        Issue(
            key="LRT-3",
            summary="x",
            status="Dev Completed",
            priority="High",
            priority_normalized="P2",
            platforms=["tizen"],
            areas=["other"],
            labels=[],
            components=[],
            fix_versions=[],
            is_open=True,
        )
    ]
    result = evaluate_go_no_go(issues, _base_config())
    assert result.decision == "GO"