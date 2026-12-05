from __future__ import annotations

import ast
import re
from dataclasses import dataclass

from .scanner import scan


@dataclass
class RawFinding:
    rule_id: str
    category: str
    severity: str
    line: int
    column: int
    title: str
    message: str
    suggestion: str


def finding(rule, category, severity, node, title, message, suggestion):
    return RawFinding(rule, category, severity, max(1, getattr(node, "lineno", 1)), max(1, getattr(node, "col_offset", 0) + 1), title, message, suggestion)


_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_SECRET_NAME = re.compile(r"(password|passwd|secret|api[_-]?key|token)", re.I)
_NOT_A_SECRET_SUFFIX = re.compile(r"_(url|uri|path|file|type|name|header|field)$", re.I)
_OS_COMMANDS = {"os.system", "os.popen", "os.popen2", "os.popen3", "commands.getoutput", "commands.getstatusoutput"}
_UNSAFE_DESERIALIZERS = {"pickle.load", "pickle.loads", "cPickle.load", "cPickle.loads", "marshal.load", "marshal.loads",
                         "dill.load", "dill.loads", "yaml.unsafe_load", "yaml.unsafe_load_all"}
_YAML_LOADERS = {"yaml.load", "yaml.load_all"}
_SAFE_YAML_LOADERS = {"SafeLoader", "CSafeLoader", "BaseLoader"}
_WEAK_HASHES = {"hashlib.md5", "hashlib.sha1"}
_SQL_EXECUTE = {"execute", "executemany", "executescript"}
_MUTABLE_FACTORIES = {"list", "dict", "set", "bytearray"}


def _dotted(node: ast.AST) -> str:
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def _import_aliases(tree: ast.AST) -> dict[str, str]:
    """Map local names to the fully-qualified names they were imported as."""
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                if item.asname:
                    aliases[item.asname] = item.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            for item in node.names:
                aliases[item.asname or item.name] = f"{node.module}.{item.name}"
    return aliases


def _resolve(node: ast.AST, aliases: dict[str, str]) -> str:
    name = _dotted(node)
    if not name:
        return ""
    head, _, rest = name.partition(".")
    full = aliases.get(head, head)
    return f"{full}.{rest}" if rest else full


def _kw(call: ast.Call, name: str):
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value
    return None


def _is_const(node, value) -> bool:
    return isinstance(node, ast.Constant) and node.value is value


def _all_string_constants(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return _all_string_constants(node.left) and _all_string_constants(node.right)
    return False


def _is_dynamic_sql(query: ast.AST) -> bool:
    if isinstance(query, ast.JoinedStr):
        return any(isinstance(part, ast.FormattedValue) for part in query.values)
    if isinstance(query, ast.BinOp) and isinstance(query.op, (ast.Add, ast.Mod)):
        return not _all_string_constants(query)
    return isinstance(query, ast.Call) and isinstance(query.func, ast.Attribute) and query.func.attr == "format"


def _secret_value(name: str, value: ast.AST | None) -> bool:
    if not name or not _SECRET_NAME.search(name) or _NOT_A_SECRET_SUFFIX.search(name):
        return False
    if not (isinstance(value, ast.Constant) and isinstance(value.value, str)):
        return False
    text = value.value.strip()
    return bool(text) and not re.match(r"https?://", text, re.I)


def _target_name(target: ast.AST) -> str:
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    if isinstance(target, ast.Subscript) and isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str):
        return target.slice.value
    return ""


def analyze_tree(tree: ast.AST, code: str) -> list[RawFinding]:
    findings: list[RawFinding] = []
    aliases = _import_aliases(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(finding("PY001", "quality", "medium", node, "استثناء عام جدًا", "التقاط كل الاستثناءات قد يخفي أخطاء غير متوقعة.", "التقط أنواع الاستثناءات المتوقعة وسجّل السياق المناسب."))

        if isinstance(node, ast.Call):
            name = _resolve(node.func, aliases)
            if name in {"eval", "builtins.eval"}:
                findings.append(finding("SEC001", "security", "critical", node, "استخدام eval", "تنفيذ نصوص ديناميكية قد يسمح بحقن كود خطير.", "استبدل eval بمحلل بيانات آمن أو خريطة صريحة للقيم المسموحة."))
            elif name in {"exec", "builtins.exec"}:
                findings.append(finding("SEC002", "security", "high", node, "استخدام exec", "تنفيذ كود ديناميكي يصعّب التدقيق وقد يسبب ثغرة.", "أعد تصميم التدفق باستخدام دوال أو أوامر مسموحة صراحة."))
            elif name in _OS_COMMANDS:
                findings.append(finding("SEC003", "security", "high", node, "استدعاء أوامر النظام", "تمرير مدخلات المستخدم إلى أوامر النظام قد يؤدي إلى command injection.", "استخدم subprocess بقائمة معاملات ثابتة وتحقق من المدخلات."))

            if name.startswith("subprocess.") and _is_const(_kw(node, "shell"), True):
                findings.append(finding("SEC006", "security", "high", node, "تشغيل أمر عبر shell=True", "shell=True يمرّر النص إلى الـ shell وقد يسمح بـ command injection إذا دخلت فيه مدخلات مستخدم.", "مرّر الأمر كقائمة معاملات بدون shell=True، أو استخدم shlex.quote إذا كان لا بد من shell."))

            if name in _UNSAFE_DESERIALIZERS:
                findings.append(finding("SEC007", "security", "high", node, "فك تسلسل غير آمن", f"{name} قد ينفّذ كودًا عشوائيًا عند قراءة بيانات غير موثوقة.", "استخدم صيغة بيانات آمنة مثل JSON، ولا تفك تسلسل بيانات من مصدر غير موثوق."))
            elif name in _YAML_LOADERS:
                loader = _kw(node, "Loader") or (node.args[1] if len(node.args) > 1 else None)
                loader_name = _dotted(loader).split(".")[-1] if loader is not None else ""
                if loader_name not in _SAFE_YAML_LOADERS:
                    findings.append(finding("SEC007", "security", "high", node, "yaml.load غير آمن", "yaml.load بدون SafeLoader قد ينشئ كائنات Python عشوائية وينفّذ كودًا.", "استخدم yaml.safe_load أو مرّر Loader=yaml.SafeLoader."))

            if name in _WEAK_HASHES and not _is_const(_kw(node, "usedforsecurity"), False):
                findings.append(finding("SEC008", "security", "medium", node, "دالة تجزئة ضعيفة", f"{name.split('.')[-1].upper()} ضعيفة ضد التصادم ولا تصلح لكلمات المرور أو التوقيعات.", "استخدم SHA-256 أو أقوى، وbcrypt/argon2 لكلمات المرور (أو usedforsecurity=False إن لم يكن الاستخدام أمنيًا)."))

            if _is_const(_kw(node, "verify"), False) or name == "ssl._create_unverified_context":
                findings.append(finding("SEC009", "security", "high", node, "تعطيل التحقق من شهادة TLS", "تعطيل التحقق يجعل الاتصال عرضة لهجمات man-in-the-middle.", "أبقِ verify=True، وإن لزم مرّر مسار شهادة CA موثوقة."))

            if isinstance(node.func, ast.Attribute) and node.func.attr in _SQL_EXECUTE and node.args and _is_dynamic_sql(node.args[0]):
                findings.append(finding("SEC005", "security", "high", node, "استعلام SQL ديناميكي", "تركيب استعلام SQL من أجزاء أو قيم ديناميكية قد يسبب SQL injection.", "استخدم parameterized queries أو prepared statements بدل تركيب النص."))

            for keyword in node.keywords:
                if _secret_value(keyword.arg or "", keyword.value):
                    findings.append(finding("SEC004", "security", "high", keyword.value, "سر مضمّن في المصدر", "يبدو أن قيمة حساسة محفوظة مباشرة داخل الكود.", "انقل السر إلى متغير بيئي أو مدير أسرار ولا ترفعه إلى Git."))

        if isinstance(node, ast.Compare):
            for op, comparator in zip(node.ops, node.comparators):
                if isinstance(op, (ast.Is, ast.IsNot)) and isinstance(comparator, ast.Constant) and isinstance(comparator.value, (str, bytes, int, float)) and not isinstance(comparator.value, bool):
                    findings.append(finding("PY002", "logic", "medium", node, "مقارنة قيمة باستخدام is", "المعامل is مخصص لمقارنة الهوية وليس القيمة.", "استخدم == أو != لمقارنة القيم."))

        if isinstance(node, ast.For) and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name) and node.iter.func.id == "range":
            arg = node.iter.args[0] if len(node.iter.args) == 1 else None
            if isinstance(arg, ast.Call) and not (isinstance(arg.func, ast.Name) and arg.func.id == "len"):
                findings.append(finding("PERF001", "performance", "low", node, "حساب مكلف داخل range", "التعبير داخل range يعاد حسابه قبل بدء الحلقة.", "احسب القيمة مرة واحدة قبل الحلقة إذا كانت لا تتغير."))

        if isinstance(node, _FUNCTIONS + (ast.Lambda,)):
            defaults = list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None]
            for default in defaults:
                mutable = isinstance(default, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)) or (
                    isinstance(default, ast.Call) and isinstance(default.func, ast.Name) and default.func.id in _MUTABLE_FACTORIES)
                if mutable:
                    findings.append(finding("PY003", "logic", "medium", default, "قيمة افتراضية قابلة للتعديل", "القيمة الافتراضية تُنشأ مرة واحدة وتُشارك بين كل الاستدعاءات، فتتراكم التغييرات بينها.", "استخدم None كقيمة افتراضية وأنشئ القائمة/القاموس داخل الدالة."))

        if isinstance(node, _FUNCTIONS):
            args = node.args
            positional = args.posonlyargs + args.args
            if positional and positional[0].arg in {"self", "cls"}:
                positional = positional[1:]
            if len(positional) + len(args.kwonlyargs) > 8:
                findings.append(finding("QLT001", "quality", "medium", node, "دالة بمعاملات كثيرة", "كثرة المعاملات تزيد صعوبة الاستخدام والاختبار.", "اجمع الإعدادات في كائن أو dataclass واضح."))
            if len(node.body) > 45:
                findings.append(finding("QLT002", "quality", "low", node, "دالة طويلة", "الدالة طويلة نسبيًا وقد تجمع أكثر من مسؤولية.", "قسّمها إلى دوال صغيرة ذات أسماء توضّح مسؤوليتها."))

        secret_hits: list[ast.AST] = []
        if isinstance(node, ast.Assign):
            if any(_secret_value(_target_name(t), node.value) for t in node.targets):
                secret_hits.append(node)
        elif isinstance(node, ast.AnnAssign):
            if _secret_value(_target_name(node.target), node.value):
                secret_hits.append(node)
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and isinstance(key.value, str) and _secret_value(key.value, value):
                    secret_hits.append(value)
        for hit in secret_hits:
            findings.append(finding("SEC004", "security", "high", hit, "سر مضمّن في المصدر", "يبدو أن قيمة حساسة محفوظة مباشرة داخل الكود.", "انقل السر إلى متغير بيئي أو مدير أسرار ولا ترفعه إلى Git."))

    lines = re.split(r"\r\n|\r|\n", code)
    for index, line in enumerate(lines, 1):
        if len(line) > 120:
            findings.append(RawFinding("QLT003", "quality", "low", index, 121, "سطر طويل", "السطر يتجاوز 120 حرفًا وقد يصعب قراءته.", "قسّم السطر إلى تعبيرات أو معاملات متعددة."))
    # TODO/FIXME are reported only when they are real comments, not text inside strings.
    # (The linear scanner is used instead of `tokenize`, which is very slow on pathological input.)
    for line_no, text in scan(code, "python").comments:
        match = re.search(r"\b(TODO|FIXME)\b", text, re.I)
        if match:
            physical = lines[line_no - 1] if line_no <= len(lines) else ""
            column = max(1, physical.upper().find(match.group(0).upper()) + 1)
            findings.append(RawFinding("QLT004", "quality", "info", line_no, column, "مهمة مؤجلة", "توجد ملاحظة TODO/FIXME في المصدر.", "حوّل الملاحظة إلى مهمة واضحة أو نفّذها قبل الإصدار."))
    return findings
