"""Regression tests for the issues found in the code review."""
import pytest
from fastapi.testclient import TestClient

from app.analyzer.engine import analyze_code
from app.main import app


def rules(code, language="python"):
    return [item["rule_id"] for item in analyze_code(code, "x", language)["findings"]]


# --- 1. a real syntax error is a syntax error, not "not code" -------------------
def test_python_syntax_error_is_not_reported_as_non_code():
    result = analyze_code("def f(:\n pass", "x.py", "python")
    ids = [item["rule_id"] for item in result["findings"]]
    assert "SYN001" in ids and "GEN000" not in ids
    assert 0 < result["score"] < 100


@pytest.mark.parametrize("text", ["hello world this is text", "هذا نص عربي وليس برنامجًا", "this is just a sentence"])
def test_prose_still_rejected(text):
    result = analyze_code(text, "x.py", "python")
    assert [item["rule_id"] for item in result["findings"]] == ["GEN000"]
    assert result["score"] == 0


@pytest.mark.parametrize("payload", ["\x00", "(" * 5000, "x = " + "[" * 3000])
def test_pathological_python_does_not_crash(payload):
    assert analyze_code(payload, "x.py", "python")["findings"]


# --- 2. brackets inside strings / comments / regex are ignored ------------------
@pytest.mark.parametrize("code,language", [
    ("const s = '(';\nfoo();", "javascript"),
    ("// smile :)\nfoo();", "javascript"),
    ("const r = /[(]/;\nfoo();", "javascript"),
    ("const r = /\\(/g.test(x);\nfoo();", "typescript"),
    ("const q = `a ${x} (`;\nfoo();", "javascript"),
    ("/* ( [ { */\nint main() { return 0; }", "c"),
    ('char c = \'{\';\nint main() { return 0; }', "c"),
    ("fn f<'a>(x: &'a str) -> &'a str { x }", "rust"),
    ("-- note (\nselect 1;", "sql"),
    ('$x = "(";\necho $x;', "php"),
    ('case $x in\n  a) echo hi ;;\nesac', "bash"),
])
def test_no_false_bracket_findings(code, language):
    found = rules(code, language)
    assert "GEN001" not in found and "GEN008" not in found


def test_real_unbalanced_brackets_still_detected():
    assert "GEN008" in rules("function f() {\n  foo(;\n", "javascript")
    assert "GEN001" in rules("foo());\n", "javascript")


def test_urls_in_strings_are_not_comments():
    result = analyze_code('const u = "http://example.com"; // real comment\nfoo();', "x.js", "javascript")
    assert result["comment_insights"]["comments"] == 1


def test_todo_in_string_is_not_reported():
    assert "GEN003" not in rules('const msg = "TODO later";\nfoo();', "javascript")
    assert "GEN003" in rules("// TODO later\nfoo();", "javascript")
    assert "QLT004" not in rules('msg = "TODO later"')
    assert "QLT004" in rules("x = 1  # TODO later")


# --- 3 + 4. Python security rules ------------------------------------------------
@pytest.mark.parametrize("code,expected", [
    ("import subprocess\nsubprocess.run(cmd, shell=True)", "SEC006"),
    ("import subprocess as sp\nsp.Popen(cmd, shell=True)", "SEC006"),
    ("import pickle\npickle.loads(data)", "SEC007"),
    ("import yaml\nyaml.load(s)", "SEC007"),
    ("import yaml\nyaml.load(s, Loader=yaml.Loader)", "SEC007"),
    ("import hashlib\nhashlib.md5(b'x')", "SEC008"),
    ("from hashlib import sha1\nsha1(b'x')", "SEC008"),
    ("import requests\nrequests.get(u, verify=False)", "SEC009"),
    ("from os import system\nsystem(cmd)", "SEC003"),
    ("cfg = {'password': 'abc123'}", "SEC004"),
    ("self.api_key = 'sk-123'", "SEC004"),
    ("settings['token'] = 'abc'", "SEC004"),
    ("client = Client(password='abc')", "SEC004"),
    ("DB_PASSWORD: str = 'abc'", "SEC004"),
    ("def f(a=[]):\n    return a", "PY003"),
    ("def f(a={}, *, b=set()):\n    return a", "PY003"),
    ("async def f(a,b,c,d,e,f,g,h,i):\n    return 1", "QLT001"),
    ('cur.execute("select * from t where id=%s" % i)', "SEC005"),
    ('cur.execute("select * from t where id={}".format(i))', "SEC005"),
])
def test_python_rules_fire(code, expected):
    assert expected in rules(code)


@pytest.mark.parametrize("code,unexpected", [
    ("import subprocess\nsubprocess.run(['ls'])", "SEC006"),
    ("import yaml\nyaml.load(s, Loader=yaml.SafeLoader)", "SEC007"),
    ("import yaml\nyaml.safe_load(s)", "SEC007"),
    ("import hashlib\nhashlib.sha256(b'x')", "SEC008"),
    ("import hashlib\nhashlib.md5(b'x', usedforsecurity=False)", "SEC008"),
    ("import platform\nplatform.system()", "SEC003"),
    ("TOKEN_URL = 'https://example.com/token'", "SEC004"),
    ("password = ''", "SEC004"),
    ("password = os.environ['PW']", "SEC004"),
    ("def f(a=None):\n    return a", "PY003"),
    ("x is True", "PY002"),
    ('cur.execute("select 1" + " from t")', "SEC005"),
    ('cur.execute("select * from t where id=?", (i,))', "SEC005"),
    ("for i in range(len(x)):\n    pass", "PERF001"),
])
def test_python_rules_do_not_false_positive(code, unexpected):
    assert unexpected not in rules(code)


def test_python_secret_and_sql_reported_once():
    found = rules('password = "abc"\ncur.execute(f"select * from t where a={x}")')
    assert found.count("SEC004") == 1 and found.count("SEC005") == 1


# --- 5. cross-language SQL / execution rules --------------------------------------
@pytest.mark.parametrize("code,language", [
    ('$q = "select * from u where id=" . $id;', "php"),
    ('$q = "select * from u where id=$id";', "php"),
    ('const q = `select * from u where id = ${id}`;', "javascript"),
    ('String q = "select * from u where id=" + id;', "java"),
    ('q = "select * from u where id=#{id}"', "ruby"),
])
def test_dynamic_sql_detected(code, language):
    assert "GEN007" in rules(code, language)


@pytest.mark.parametrize("code,language", [
    ("const label = 'from here';\nconst x = a + b;", "javascript"),
    ('const q = "select * from u where id = $1";', "javascript"),
    ("total = price + tax; // where from", "javascript"),
    ("select * from users where id = 1;", "sql"),
    ("select a || b from t;", "sql"),
])
def test_no_false_dynamic_sql(code, language):
    assert "GEN007" not in rules(code, language)


def test_regexp_exec_is_not_flagged_but_eval_is():
    assert "GEN004" not in rules("const m = /a(b)/.exec(s);\nfoo(m);", "javascript")
    assert "GEN004" in rules("eval(x);", "javascript")
    assert "GEN004" in rules("const f = new Function('return 1');", "javascript")
    assert "GEN004" in rules('eval "$cmd"', "bash")
    assert "GEN004" not in rules('echo "eval is evil"', "bash")


def test_new_cross_language_rules():
    assert "GEN009" in rules("el.innerHTML = userInput;", "javascript")
    assert "GEN009" not in rules("el.textContent = userInput;", "javascript")
    assert "GEN010" in rules("<?php\nsystem($cmd);", "php")
    assert "GEN010" in rules("int main() { system(cmd); }", "c")
    assert "GEN006" in rules("fn main() { dbg!(x); }", "rust")
    assert "GEN005" in rules('{"password": "hunter2"}', "javascript")
    assert "GEN005" not in rules('const password = "";', "javascript")
    assert "GEN005" not in rules('// password = "x"\nfoo();', "javascript")


# --- 6. API hardening --------------------------------------------------------------
def test_cors_is_off_by_default():
    client = TestClient(app)
    response = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_rate_limit(monkeypatch):
    from app import main

    main._hits.clear()
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "3")
    client = TestClient(app)
    codes = [client.post("/api/analyze", json={"code": "print(1)"}).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    assert client.get("/api/health").status_code == 200  # only /api/analyze is limited
    main._hits.clear()


def test_validation_errors_stay_422():
    client = TestClient(app)
    assert client.post("/api/analyze", json={"code": "", "language": "python"}).status_code == 422
    assert client.post("/api/analyze", json={"code": "x", "language": "cobol"}).status_code == 422
