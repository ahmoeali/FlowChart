"""المصدر الموحد لتقييم المعادلات، المقارنات، التحقق من المخطط، وتوليد الخوارزمية النصية."""

from typing import Any, Callable, Union

from ..constants import (
    COMPARATORS,
    OPERATORS,
    WESTERN_DIGITS,
    get_comparator_info,
    get_operator_symbol,
)
from .models import ValidationResult

FormatFn = Callable[[Any], str]

_ARITHMETIC_CYCLE = [code for code, _label, _sym in OPERATORS if code != "assign"]
_COMPARATOR_CYCLE = [code for code, _label, _sym in COMPARATORS]


def clean_num(val: float) -> Union[int, float]:
    """تحويل الأعداد الصحيحة العشرية (مثل 5.0) إلى int لسهولة القراءة للطلاب."""
    if isinstance(val, float) and val.is_integer():
        return int(val)
    return val


def evaluate_operand(operand: Any, variables: dict[str, Any]) -> tuple[bool, Union[float, str]]:
    text = str(operand).strip()
    normalized = text.translate(WESTERN_DIGITS)
    try:
        if normalized != "":
            return True, float(normalized)
    except ValueError:
        pass
    if text in variables:
        return True, float(variables[text])
    return False, f"المتغير ({text}) ليس له قيمة في الذاكرة بعد! هل نسيت إضافته في شكل (إدخال)؟"


def evaluate_arithmetic(op: str, left: float, right: float = 0.0) -> tuple[bool, Union[int, float, str]]:
    """تنفيذ العملية الحسابية مع الحفاظ على التقريب لمنزلتين عشريتين في القسمة."""
    if op == "assign":
        return True, clean_num(left)
    if op == "+":
        return True, clean_num(left + right)
    if op == "-":
        return True, clean_num(left - right)
    if op == "*":
        return True, clean_num(left * right)
    if op == "/":
        if right == 0:
            return False, "لا يمكن القسمة على صفر (0) في الرياضيات!"
        return True, clean_num(round(left / right, 2))
    return False, f"عملية حسابية غير معروفة: ({op})"


def evaluate_comparison(cmp_code: str, left: float, right: float) -> bool:
    if cmp_code == ">":
        return left > right
    if cmp_code == "<":
        return left < right
    if cmp_code == "==":
        return left == right
    if cmp_code == ">=":
        return left >= right
    if cmp_code == "<=":
        return left <= right
    if cmp_code == "!=":
        return left != right
    return False


def format_process_expr(data: dict[str, Any], fmt_fn: FormatFn) -> str:
    target = data.get("targetVar", "ج")
    left = fmt_fn(data.get("leftOperand", "أ"))
    op = data.get("operator", "+")
    right = fmt_fn(data.get("rightOperand", "ب"))
    if op == "assign":
        return f"{target} = {left}"
    sym = get_operator_symbol(op)
    return f"{target} = {left} {sym} {right}"


def next_operator(current: str) -> str:
    idx = _ARITHMETIC_CYCLE.index(current) if current in _ARITHMETIC_CYCLE else -1
    return _ARITHMETIC_CYCLE[(idx + 1) % len(_ARITHMETIC_CYCLE)]


def next_comparator(current: str) -> str:
    idx = _COMPARATOR_CYCLE.index(current) if current in _COMPARATOR_CYCLE else -1
    return _COMPARATOR_CYCLE[(idx + 1) % len(_COMPARATOR_CYCLE)]


def validate_graph(graph: dict[str, Any]) -> ValidationResult:
    nodes = graph.get("nodes", [])
    conns = graph.get("connections", [])

    start_nodes = [n for n in nodes if n["type"] == "start"]
    if not start_nodes:
        return ValidationResult(
            ok=False,
            error_message="تنبيه لطيف: لا يوجد شكل (بداية) في المخطط! اسحب شكل البداية من اليمين.",
        )
    if len(start_nodes) > 1:
        return ValidationResult(
            ok=False,
            error_message="يوجد أكثر من شكل (بداية)! يجب أن يحتوي المخطط على بداية واحدة فقط.",
            error_node_id=start_nodes[1]["id"],
        )

    end_nodes = [n for n in nodes if n["type"] == "end"]
    if not end_nodes:
        return ValidationResult(
            ok=False,
            error_message="تنبيه لطيف: نسيت إضافة شكل (نهاية) في آخر المخطط!",
        )

    start_out = next((c for c in conns if c["from"] == start_nodes[0]["id"]), None)
    if not start_out:
        return ValidationResult(
            ok=False,
            error_message="شكل (البداية) غير موصل بأي سهم! اسحب سهماً من النقطة أسفل البداية.",
            error_node_id=start_nodes[0]["id"],
        )

    return ValidationResult(ok=True, start_node=start_nodes[0])


def generate_pseudocode(graph: dict[str, Any], fmt_fn: FormatFn) -> list[str]:
    nodes = graph.get("nodes", [])
    if not nodes:
        return []
    sorted_nodes = sorted(nodes, key=lambda n: n.get("y", 0))
    steps: list[str] = []
    num = 1
    for n in sorted_nodes:
        ntype = n["type"]
        if ntype == "connector":
            continue
        d = n.get("data") or {}
        if ntype == "start":
            text = "البداية"
        elif ntype == "input":
            vars_txt = " ، ".join(
                v.get("name", "أ") if v.get("mode") == "prompt" else f"{v.get('name', 'أ')} = {fmt_fn(v.get('value', 0))}"
                for v in (d.get("vars") or [])
            )
            text = f"إدخال القيم: ({vars_txt})"
        elif ntype == "process":
            text = f"احسب العملية: {format_process_expr(d, fmt_fn)}"
        elif ntype == "decision":
            _, label, _ = get_comparator_info(d.get("comparator", ">"))
            text = (
                f"تحقق من الشرط: هل ({fmt_fn(d.get('leftOperand', 'ج'))} "
                f"{label} {fmt_fn(d.get('rightOperand', '10'))}) ؟ (تفرع نعم / لا)"
            )
        elif ntype == "output":
            if d.get("outputType") == "text":
                text = f'اطبع العبارة: "{d.get("customText", "")}"'
            else:
                text = f"اطبع قيمة المتغير ({d.get('varName', 'ج')})"
        elif ntype == "end":
            text = "النهاية"
        else:
            continue
        steps.append(f"{fmt_fn(num)}. {text}")
        num += 1
    return steps
