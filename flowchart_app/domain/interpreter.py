"""محرك التنفيذ النقي (Pure Interpreter) بدون أي اعتماد على PyQt5."""

from typing import Any, Callable, Optional, Protocol

from .expressions import (
    clean_num,
    evaluate_arithmetic,
    evaluate_comparison,
    evaluate_operand,
    format_process_expr,
    validate_graph,
)
from .models import ExecutionSnapshot, StepOutcome

FormatFn = Callable[[Any], str]


class InputProvider(Protocol):
    """واجهة توفير القيم التفاعلية لشكل الإدخال (None تعني إلغاء العملية)."""

    def request_value(self, var_name: str, default: float) -> Optional[float]:
        ...


class FixedDefaultInputProvider:
    """مزود إدخال يعتمد القيمة الافتراضية دون إظهار نافذة تفاعلية (للاختبار والتشغيل السريع)."""

    def request_value(self, var_name: str, default: float) -> Optional[float]:
        return float(default)


class FlowInterpreter:
    """آلة حالة نقية لتنفيذ المخططات الانسيابية خطوة بخطوة."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.status = "idle"  # idle | running | paused | completed | error
        self.current_node_id: Optional[str] = None
        self.variables: dict[str, Any] = {}
        self.last_updated_var: Optional[str] = None
        self.operations_log: list[dict[str, Any]] = []
        self.results_log: list[dict[str, Any]] = []
        self.printed_lines: list[str] = []
        self.calc_counter = 0
        self.transition_count = 0

    def snapshot(self) -> dict[str, Any]:
        return ExecutionSnapshot(
            status=self.status,
            variables=self.variables,
            operations_log=self.operations_log,
            results_log=self.results_log,
            printed_lines=self.printed_lines,
        ).to_dict()

    def _error(self, message: str, node_id: Optional[str] = None) -> StepOutcome:
        self.status = "error"
        return StepOutcome(
            ok=False,
            keep_running=False,
            status="error",
            status_emoji="⚠️",
            status_text=message,
            status_mode="error",
            error_node_id=node_id,
            sound_kind="error",
            toast_message=message,
            toast_kind="error",
        )

    def prepare_next_transition(
        self,
        graph: dict[str, Any],
        max_steps: int,
        fmt_fn: FormatFn,
    ) -> StepOutcome:
        nodes = graph.get("nodes", [])
        conns = graph.get("connections", [])

        # الخطوة الأولى: فحص المخطط والوقوف عند البداية
        if self.current_node_id is None:
            validation = validate_graph(graph)
            if not validation.ok:
                return self._error(validation.error_message, validation.error_node_id)
            start_node = validation.start_node
            self.current_node_id = start_node["id"]
            self.transition_count = 1
            return StepOutcome(
                ok=True,
                keep_running=True,
                status=self.status,
                status_emoji="▶️",
                status_text="بدأ تنفيذ المخطط الانسيابي...",
                status_mode="running",
                highlight_node_id=self.current_node_id,
                highlight_badge="بداية",
                highlight_color_idx=0,
                sound_kind="step",
            )

        if self.transition_count > max_steps:
            return self._error(
                f"توقف تلقائي: دار المخطط أكثر من ({fmt_fn(max_steps)}) خطوة! تحقق من شرط الحلقة التكرارية حتى لا يستمر بلا نهاية."
            )

        current_node = next((n for n in nodes if n["id"] == self.current_node_id), None)
        if not current_node:
            return StepOutcome(ok=False, keep_running=False, status=self.status)

        chosen_conn = None
        decision_msg = ""
        if current_node["type"] == "decision":
            d = current_node.get("data") or {}
            ok_l, lv = evaluate_operand(d.get("leftOperand", "ج"), self.variables)
            if not ok_l:
                return self._error(str(lv), current_node["id"])
            ok_r, rv = evaluate_operand(d.get("rightOperand", "10"), self.variables)
            if not ok_r:
                return self._error(str(rv), current_node["id"])

            cmp_code = d.get("comparator", ">")
            cond_res = evaluate_comparison(cmp_code, float(lv), float(rv))
            branch_port = "yes" if cond_res else "no"
            branch_word = "نعم ✅" if cond_res else "لا ❌"
            decision_msg = (
                f"التحقق من الشرط ({fmt_fn(clean_num(float(lv)))} {cmp_code} "
                f"{fmt_fn(clean_num(float(rv)))}) ⬅️ النتيجة: {branch_word}"
            )
            chosen_conn = next(
                (c for c in conns if c["from"] == current_node["id"] and c.get("fromPort") == branch_port),
                None,
            )
            if not chosen_conn:
                return self._error(
                    f"فرع ({'نعم' if cond_res else 'لا'}) في شكل القرار غير موصل بأي سهم!",
                    current_node["id"],
                )
        elif current_node["type"] != "end":
            chosen_conn = next((c for c in conns if c["from"] == current_node["id"]), None)
            if not chosen_conn:
                return self._error("هذا الشكل غير موصل بسهم إلى الخطوة التالية!", current_node["id"])

        if not chosen_conn:
            return StepOutcome(ok=False, keep_running=False, status=self.status)

        target_node = next((n for n in nodes if n["id"] == chosen_conn["to"]), None)
        if not target_node:
            return StepOutcome(ok=False, keep_running=False, status=self.status)

        return StepOutcome(
            ok=True,
            keep_running=True,
            status=self.status,
            status_emoji="🔀" if decision_msg else "",
            status_text=decision_msg,
            status_mode="running",
            chosen_connection=chosen_conn,
            target_node=target_node,
        )

    def execute_arrival(
        self,
        target_node: dict[str, Any],
        input_provider: InputProvider,
        fmt_fn: FormatFn,
    ) -> StepOutcome:
        self.current_node_id = target_node["id"]
        self.transition_count += 1
        ntype = target_node["type"]
        d = target_node.get("data") or {}

        if ntype == "input":
            vars_list = d.get("vars") or []
            for v in vars_list:
                vname = v.get("name", "أ")
                val = v.get("value", 0)
                if v.get("mode") == "prompt":
                    default_val = float(self.variables.get(vname, val if val is not None else 0))
                    provided = input_provider.request_value(vname, default_val)
                    if provided is None:
                        self.status = "paused"
                        return StepOutcome(
                            ok=True,
                            keep_running=False,
                            status="paused",
                            status_emoji="⏸️",
                            status_text="تم إلغاء إدخال القيمة — تم إيقاف التنفيذ مؤقتاً.",
                            status_mode="",
                            paused_by_cancel=True,
                        )
                    val = provided
                self.variables[vname] = clean_num(float(val))
                self.last_updated_var = vname

            summary = " ، ".join(
                f"{v.get('name', 'أ')}={fmt_fn(self.variables.get(v.get('name', 'أ'), 0))}" for v in vars_list
            )
            return StepOutcome(
                ok=True,
                keep_running=True,
                status=self.status,
                status_emoji="📥",
                status_text=f"تم إدخال القيم في الذاكرة: {summary}",
                status_mode="running",
                highlight_node_id=target_node["id"],
                highlight_badge="إدخال",
                highlight_color_idx=self.transition_count,
                sound_kind="step",
                monitor_dirty=True,
            )

        if ntype == "process":
            target_var = d.get("targetVar", "ج")
            ok_l, val_l = evaluate_operand(d.get("leftOperand", "أ"), self.variables)
            if not ok_l:
                return self._error(str(val_l), target_node["id"])

            op = d.get("operator", "+")
            val_r = 0.0
            if op != "assign":
                ok_r, eval_r = evaluate_operand(d.get("rightOperand", "ب"), self.variables)
                if not ok_r:
                    return self._error(str(eval_r), target_node["id"])
                val_r = float(eval_r)

            ok_calc, result_val = evaluate_arithmetic(op, float(val_l), val_r)
            if not ok_calc:
                return self._error(str(result_val), target_node["id"])

            self.variables[target_var] = result_val
            self.last_updated_var = target_var
            self.calc_counter += 1

            expr_text = format_process_expr(d, fmt_fn)
            res_text = f"{target_var} = {fmt_fn(result_val)}"
            self.operations_log.append(
                {"num": self.calc_counter, "nodeId": target_node["id"], "text": expr_text}
            )
            self.results_log.append(
                {"num": self.calc_counter, "nodeId": target_node["id"], "text": res_text}
            )
            return StepOutcome(
                ok=True,
                keep_running=True,
                status=self.status,
                status_emoji="🧮",
                status_text=f"العملية ({fmt_fn(self.calc_counter)}): [ {expr_text} ] ⬅️ الناتج: {res_text}",
                status_mode="running",
                highlight_node_id=target_node["id"],
                highlight_badge=f"عملية {fmt_fn(self.calc_counter)}",
                highlight_color_idx=self.calc_counter,
                sound_kind="step",
                monitor_dirty=True,
            )

        if ntype == "decision":
            return StepOutcome(
                ok=True,
                keep_running=True,
                status=self.status,
                status_emoji="🤔",
                status_text=(
                    f"فحص الشرط: هل ({d.get('leftOperand', 'ج')} "
                    f"{d.get('comparator', '>')} {d.get('rightOperand', '10')}) ؟"
                ),
                status_mode="running",
                highlight_node_id=target_node["id"],
                highlight_badge="تحقق 🔀",
                highlight_color_idx=self.transition_count,
                sound_kind="step",
            )

        if ntype == "output":
            if d.get("outputType") == "text":
                out_str = d.get("customText", "")
            else:
                vn = d.get("varName", "ج")
                if vn not in self.variables:
                    return self._error(f"المتغير ({vn}) المراد طباعته ليس له قيمة بعد!", target_node["id"])
                out_str = f"{vn} = {fmt_fn(self.variables[vn])}"
            self.printed_lines.append(out_str)
            return StepOutcome(
                ok=True,
                keep_running=True,
                status=self.status,
                status_emoji="📤",
                status_text=f"تمت الطباعة على الشاشة: {out_str}",
                status_mode="running",
                highlight_node_id=target_node["id"],
                highlight_badge="طباعة 📤",
                highlight_color_idx=self.transition_count,
                sound_kind="step",
                monitor_dirty=True,
            )

        if ntype == "connector":
            return StepOutcome(
                ok=True,
                keep_running=True,
                status=self.status,
                highlight_node_id=target_node["id"],
                highlight_badge="●",
                highlight_color_idx=self.transition_count,
            )

        if ntype == "end":
            self.status = "completed"
            return StepOutcome(
                ok=True,
                keep_running=False,
                status="completed",
                status_emoji="🎉",
                status_text="اكتمل تنفيذ المخطط الانسيابي بنجاح! أحسنت العمل.",
                status_mode="completed",
                highlight_node_id=target_node["id"],
                highlight_badge="نهاية ✅",
                highlight_color_idx=3,
                sound_kind="success",
                toast_message="اكتمل تنفيذ المخطط بنجاح! راجع العمليات والنواتج على اليسار 🎉",
                toast_kind="success",
            )

        return StepOutcome(ok=True, keep_running=True, status=self.status)
