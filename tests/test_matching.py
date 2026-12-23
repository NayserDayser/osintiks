from opentrace.services.matching import normalize_name, compare_names

def test_normalize():
    assert normalize_name("ООО «Ромашка»") == "ооо ромашка"

def test_compare():
    score, reason = compare_names("Acme Ltd", "ACME Ltd.")
    assert score == 100
    assert "совпадение" in reason.lower()
