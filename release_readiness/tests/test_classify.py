from release_readiness.classify import extract_issue_keys, infer_functional_area, infer_platform


def test_extract_issue_keys():
    assert extract_issue_keys("fix STV-1234 and STV-99") == ["STV-1234", "STV-99"]


def test_infer_platform_from_labels():
    assert infer_platform("EPG bug", ["tizen", "wgt"]) == "Tizen"


def test_infer_functional_area_login():
    assert infer_functional_area("OTP loop on webOS") == "Login/OTP"