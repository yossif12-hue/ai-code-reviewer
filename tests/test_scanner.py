import random
import time

import pytest

from app.analyzer.engine import analyze_code
from app.analyzer.scanner import scan
from app.models import SUPPORTED_LANGUAGES

ALPHABET = list("(){}[]'\"`/*#-\\\n $a1;:=<>.,!?%@&|") + ["//", "/*", "*/", "--", "${", "'''", '"""', "#{", "\r\n"]


@pytest.mark.parametrize("language", sorted(SUPPORTED_LANGUAGES))
def test_scanner_preserves_length_and_newlines(language):
    rng = random.Random(1234)
    for _ in range(300):
        text = "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 80)))
        result = scan(text, language)
        assert len(result.no_comments) == len(text) == len(result.no_strings)
        newlines = [i for i, ch in enumerate(text) if ch == "\n"]
        assert newlines == [i for i, ch in enumerate(result.no_strings) if ch == "\n"]
        assert newlines == [i for i, ch in enumerate(result.no_comments) if ch == "\n"]


def test_python_triple_quoted_hash_is_not_a_comment():
    code = 'text = """\n# not a comment\nTODO inside string\n"""\nx = 1  # real\n'
    assert [t.strip() for _, t in scan(code, "python").comments] == ["real"]
    assert "QLT004" not in [f["rule_id"] for f in analyze_code(code, "x", "python")["findings"]]


def test_broken_python_comments_are_still_counted_without_tokenize():
    result = analyze_code("def f(:\n  pass  # note\n", "x", "python")
    assert result["comment_insights"]["comments"] == 1


@pytest.mark.parametrize("language", ["python", "javascript", "rust", "sql", "bash"])
@pytest.mark.parametrize(
    "payload",
    ["/" * 200_000, "'" * 200_000, "\\" * 200_000, "x = /" * 40_000, "/*" + "a" * 199_998],
    ids=["slashes", "quotes", "backslashes", "regex-ish", "open-block-comment"],
)
def test_adversarial_inputs_stay_fast(language, payload):
    started = time.perf_counter()
    analyze_code(payload[:200_000], "x", language)
    assert time.perf_counter() - started < 1.5
