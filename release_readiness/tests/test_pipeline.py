from release_readiness.config import Settings
from release_readiness.pipeline import run_pipeline


def test_demo_pipeline_no_llm_produces_no_go_with_blockers():
    settings = Settings()
    bundle = run_pipeline(settings, "2026.12.1", demo=True, use_llm=False)
    assert bundle.decision.open_count == 5
    assert bundle.decision.blocking_count >= 1
    assert bundle.decision.unverified_fix_count >= 2
    assert "Smart TV Release Readiness" in bundle.markdown
    assert "STV-4755" in bundle.markdown
    assert "Unverified Git fixes" in bundle.markdown