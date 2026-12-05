from app.analyzer.engine import analyze_code


def test_plain_text_is_not_reported_as_perfect_python():
    result = analyze_code("hello", "text.py", "python")
    assert result["score"] == 0
    assert result["findings"][0]["rule_id"] == "GEN000"
    assert "does not look like source code" in result["summary"]


def test_arabic_sentence_is_not_reported_as_code():
    result = analyze_code("هذا نص عربي وليس برنامجًا", "text.py", "python")
    assert result["score"] < 100
    assert any(item["rule_id"] == "GEN000" for item in result["findings"])


def test_generic_language_rejects_plain_text():
    result = analyze_code("this is just a sentence", "note.js", "javascript")
    assert result["score"] == 0
    assert any(item["rule_id"] == "GEN000" for item in result["findings"])


def test_simple_real_code_is_accepted():
    result = analyze_code("print('hello')", "hello.py", "python")
    assert not any(item["rule_id"] == "GEN000" for item in result["findings"])
    assert result["score"] > 0
