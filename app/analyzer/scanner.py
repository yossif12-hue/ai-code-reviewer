"""Lightweight lexical scanner used by the cross-language analyzer.

It is not a real tokenizer. It only separates *code*, *string contents* and
*comments* so that rules (bracket balance, eval/exec, secrets, SQL...) do not
fire on text that lives inside a string literal or a comment.

Line numbers are preserved: every output has exactly the same newlines as the
input, and blanked text is replaced by spaces so columns stay aligned.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_C_LIKE = {"javascript", "typescript", "java", "c", "cpp", "csharp", "go", "rust", "kotlin", "swift", "php"}

LINE_COMMENTS = {
    **{lang: ("//",) for lang in _C_LIKE},
    "php": ("//", "#"),
    "ruby": ("#",),
    "bash": ("#",),
    "python": ("#",),
    "sql": ("--",),
}
BLOCK_COMMENTS = {lang: ("/*", "*/") for lang in _C_LIKE | {"sql"}}
BACKTICK_STRINGS = {"javascript", "typescript", "go"}
TRIPLE_QUOTE = {"java", "kotlin", "swift", "python"}
REGEX_LITERALS = {"javascript", "typescript"}

# `'a` (a lifetime) must not be treated as the start of a string in Rust.
_RUST_CHAR = re.compile(r"'(?:\\[^']*|[^'\\])'")
_BLANK = re.compile(r"[^\n]")
_REGEX_KEYWORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else", "do"}


@dataclass
class ScanResult:
    no_comments: str  # comments blanked, string literals intact
    no_strings: str  # comments and string contents blanked (quotes are kept)
    comments: list[tuple[int, str]] = field(default_factory=list)  # (start line, raw text)


def _blank(segment: str) -> str:
    return _BLANK.sub(" ", segment)


def _regex_allowed(code: str, i: int, prev_sig: str) -> bool:
    if not prev_sig:
        return True
    if prev_sig.isalnum() or prev_sig in "_$":
        word = re.search(r"(\w+)\s*$", code[max(0, i - 16):i])
        return bool(word and word.group(1) in _REGEX_KEYWORDS)
    if prev_sig in ")]}\"'`":
        return False
    return True


def _scan_regex(code: str, i: int) -> int:
    """Return the index just after a regex literal starting at ``i`` or -1."""
    n = len(code)
    j = i + 1
    in_class = False
    while j < n:
        ch = code[j]
        if ch == "\n":
            return -1
        if ch == "\\":
            j += 2
            continue
        if ch == "[":
            in_class = True
        elif ch == "]":
            in_class = False
        elif ch == "/" and not in_class:
            return j + 1
        j += 1
    return -1


def scan(code: str, language: str) -> ScanResult:
    line_prefixes = LINE_COMMENTS.get(language, ("//",))
    block = BLOCK_COMMENTS.get(language)
    quotes = {"'", '"'} | ({"`"} if language in BACKTICK_STRINGS else set())

    specials = {"\n"} | quotes | {p[0] for p in line_prefixes}
    if block:
        specials.add(block[0][0])
    if language in REGEX_LITERALS:
        specials.add("/")
    special_re = re.compile("[" + re.escape("".join(specials)) + "]")

    nc: list[str] = []
    ns: list[str] = []
    comments: list[tuple[int, str]] = []
    n = len(code)
    i = 0
    line = 1
    prev_sig = ""

    while i < n:
        m = special_re.search(code, i)
        if m is None:
            chunk = code[i:]
            nc.append(chunk)
            ns.append(chunk)
            break
        if m.start() > i:
            chunk = code[i:m.start()]
            nc.append(chunk)
            ns.append(chunk)
            stripped = chunk.rstrip()
            if stripped:
                prev_sig = stripped[-1]
            i = m.start()
        c = code[i]

        if c == "\n":
            nc.append(c)
            ns.append(c)
            line += 1
            i += 1
            continue

        # ---- line comments -------------------------------------------------
        prefix = None
        for p in line_prefixes:
            if code.startswith(p, i):
                if language == "bash" and p == "#" and i > 0 and not code[i - 1].isspace() and code[i - 1] not in ";&|(":
                    continue  # $#, ${#var}
                prefix = p
                break
        if prefix:
            j = code.find("\n", i)
            j = n if j == -1 else j
            comments.append((line, code[i + len(prefix):j].strip()))
            blank = " " * (j - i)
            nc.append(blank)
            ns.append(blank)
            i = j
            continue

        # ---- block comments ------------------------------------------------
        if block and code.startswith(block[0], i):
            close = code.find(block[1], i + len(block[0]))
            if close == -1:
                end, inner_end = n, n
            else:
                end, inner_end = close + len(block[1]), close
            segment = code[i:end]
            comments.append((line, code[i + len(block[0]):inner_end]))
            blank = _blank(segment)
            nc.append(blank)
            ns.append(blank)
            line += segment.count("\n")
            i = end
            continue

        # ---- triple-quoted strings (Java text blocks, Kotlin/Swift, Python) -
        if language in TRIPLE_QUOTE and c in "\"'" and code.startswith(c * 3, i) and (c == '"' or language == "python"):
            delim = c * 3
            close = code.find(delim, i + 3)
            end = n if close == -1 else close + 3
            segment = code[i:end]
            nc.append(segment)
            ns.append(delim + _blank(segment[3:-3] if close != -1 else segment[3:]) + (delim if close != -1 else ""))
            line += segment.count("\n")
            prev_sig = c
            i = end
            continue

        # ---- regex literals (JS/TS) ---------------------------------------
        if c == "/" and language in REGEX_LITERALS:
            end = _scan_regex(code, i) if _regex_allowed(code, i, prev_sig) else -1
            if end == -1:
                nc.append(c)
                ns.append(c)
                prev_sig = c
                i += 1
                continue
            segment = code[i:end]
            nc.append(segment)
            ns.append("/" + _blank(segment[1:-1]) + "/")
            prev_sig = "/"
            i = end
            continue

        # ---- ordinary string literals -------------------------------------
        if c in quotes:
            if language == "rust" and c == "'":
                rm = _RUST_CHAR.match(code, i)
                if rm is None:  # lifetime such as 'a
                    nc.append(c)
                    ns.append(c)
                    prev_sig = c
                    i += 1
                    continue
                segment = rm.group(0)
                nc.append(segment)
                ns.append("'" + _blank(segment[1:-1]) + "'")
                prev_sig = "'"
                i = rm.end()
                continue

            multiline = c == "`"
            j = i + 1
            closed = False
            while j < n:
                d = code[j]
                if d == "\\" and language != "sql":
                    j += 2
                    continue
                if d == c:
                    closed = True
                    break
                if d == "\n" and not multiline:
                    break
                j += 1
            j = min(j, n)
            end = j + 1 if closed else j
            segment = code[i:end]
            nc.append(segment)
            inner = segment[1:-1] if closed else segment[1:]
            ns.append(c + _blank(inner) + (c if closed else ""))
            line += segment.count("\n")
            prev_sig = c
            i = end
            continue

        # Special character that is not active in this context.
        nc.append(c)
        ns.append(c)
        prev_sig = c
        i += 1

    return ScanResult("".join(nc), "".join(ns), comments)
