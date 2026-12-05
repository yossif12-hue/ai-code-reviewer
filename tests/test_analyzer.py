from app.analyzer.engine import analyze_python


def test_detects_syntax_error():
    result = analyze_python("def broken(:\n pass")
    assert result["score"] < 100
    assert any(item["category"] == "syntax" for item in result["findings"])


def test_detects_security_and_quality_rules():
    result = analyze_python('API_KEY = "secret"\nvalue = eval("1+1")\ntry:\n pass\nexcept:\n pass\n# TODO: fix')
    rules = {item["rule_id"] for item in result["findings"]}
    assert {"SEC001", "SEC004", "PY001", "QLT004"}.issubset(rules)
    assert result["comment_insights"]["todos"] == 1


def test_clean_code_has_high_score():
    result = analyze_python('"""Adds two numbers."""\ndef add(a: int, b: int) -> int:\n    """Return the sum."""\n    return a + b\n')
    assert result["score"] >= 90
    assert result["comment_insights"]["docstrings"] == 2
