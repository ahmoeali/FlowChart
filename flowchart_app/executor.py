"""محرك التنفيذ البطيء والخطوي للمخطط الانسيابي وتوليد الخوارزمية النصية."""

from PyQt5.QtCore import QObject, QTimer, QVariantAnimation, pyqtSignal

from .constants import WESTERN_DIGITS, get_comparator_info
from .dialogs.student_info_dialog import RuntimeInputDialog
from .graphics_items import format_process_expr


class FlowExecutor(QObject):
    statusChanged = pyqtSignal(str, str, str)  # emoji, text, mode
    monitorUpdated = pyqtSignal(list, list, dict, object, list)  # ops, results, vars, last_var, printed
    stateChanged = pyqtSignal(str)  # status
    toastRequested = pyqtSignal(str, str)  # message, kind
    nodeSelected = pyqtSignal(str)

    def __init__(self, canvas_view, settings_manager, parent=None):
        super().__init__(parent)
        self.canvas = canvas_view
        self.settings_manager = settings_manager
        self.speed_value = 3  # 1 (بطيء) .. 5 (سريع)

        self.auto_timer = QTimer(self)
        self.auto_timer.setSingleShot(True)
        self.auto_timer.timeout.connect(self._on_auto_tick)

        self._anim = None
        self._anim_conn = None
        self._anim_pending_next = None
        self._fast_mode = False

        self.reset_state_vars()

    def reset_state_vars(self):
        self.status = "idle"  # idle | running | paused | completed | error
        self.current_node_id = None
        self.variables = {}
        self.last_updated_var = None
        self.operations_log = []
        self.results_log = []
        self.printed_lines = []
        self.calc_counter = 0
        self.transition_count = 0

    def get_state_snapshot(self) -> dict:
        return {
            "status": self.status,
            "variables": dict(self.variables),
            "operations_log": list(self.operations_log),
            "results_log": list(self.results_log),
            "printed_lines": list(self.printed_lines),
        }

    def set_speed(self, val: int):
        self.speed_value = max(1, min(5, int(val)))

    def get_delay_ms(self) -> int:
        return {1: 1700, 2: 1350, 3: 1000, 4: 680, 5: 400}.get(self.speed_value, 1000)

    def validate_graph(self, graph: dict):
        nodes = graph.get("nodes", [])
        conns = graph.get("connections", [])

        start_nodes = [n for n in nodes if n["type"] == "start"]
        if not start_nodes:
            return False, "تنبيه لطيف: لا يوجد شكل (بداية) في المخطط! اسحب شكل البداية من اليمين.", None
        if len(start_nodes) > 1:
            return (
                False,
                "يوجد أكثر من شكل (بداية)! يجب أن يحتوي المخطط على بداية واحدة فقط.",
                start_nodes[1]["id"],
            )

        end_nodes = [n for n in nodes if n["type"] == "end"]
        if not end_nodes:
            return False, "تنبيه لطيف: نسيت إضافة شكل (نهاية) في آخر المخطط!", None

        start_out = next((c for c in conns if c["from"] == start_nodes[0]["id"]), None)
        if not start_out:
            return (
                False,
                "شكل (البداية) غير موصل بأي سهم! اسحب سهماً من النقطة أسفل البداية.",
                start_nodes[0]["id"],
            )

        return True, start_nodes[0], None

    def _evaluate_operand(self, operand):
        text = str(operand).strip()
        normalized = text.translate(WESTERN_DIGITS)
        try:
            if normalized != "":
                return True, float(normalized)
        except ValueError:
            pass
        if text in self.variables:
            return True, float(self.variables[text])
        return False, f"المتغير ({text}) ليس له قيمة في الذاكرة بعد! هل نسيت إضافته في شكل (إدخال)؟"

    def _clean_num(self, val: float):
        if isinstance(val, float) and val.is_integer():
            return int(val)
        return val

    def _emit_monitor(self):
        self.monitorUpdated.emit(
            self.operations_log,
            self.results_log,
            self.variables,
            self.last_updated_var,
            self.printed_lines,
        )

    def _highlight_node(self, node_id: str, badge_text: str, color_idx: int):
        for nid, item in self.canvas.node_items.items():
            if item.is_executing:
                item.set_exec_state(False, True, "", color_idx)
        target = self.canvas.node_items.get(node_id)
        if target:
            target.set_exec_state(True, True, badge_text, color_idx)

    def _fail_with_error(self, msg: str, node_id=None):
        self.auto_timer.stop()
        self.status = "error"
        self.statusChanged.emit("⚠️", msg, "error")
        self.toastRequested.emit(msg, "error")
        self.settings_manager.play_sound("error")
        if node_id:
            self.nodeSelected.emit(node_id)
        self.stateChanged.emit(self.status)
        return False

    def _execute_node_arrival(self, target_node: dict) -> bool:
        fmt = self.settings_manager.format_num
        ntype = target_node["type"]
        d = target_node.get("data") or {}

        if ntype == "input":
            vars_list = d.get("vars") or []
            for v in vars_list:
                vname = v.get("name", "أ")
                val = v.get("value", 0)
                if v.get("mode") == "prompt" and not self._fast_mode:
                    was_running = self.status == "running"
                    if was_running:
                        self.auto_timer.stop()
                    dlg = RuntimeInputDialog(
                        vname,
                        self.variables.get(vname, 2),
                        self.canvas.window(),
                    )
                    dlg.exec_()
                    val = dlg.get_value()
                self.variables[vname] = self._clean_num(float(val))
                self.last_updated_var = vname

            summary = " ، ".join(f"{v.get('name', 'أ')}={fmt(self.variables.get(v.get('name', 'أ'), 0))}" for v in vars_list)
            self._highlight_node(target_node["id"], "إدخال", self.transition_count)
            self.statusChanged.emit("📥", f"تم إدخال القيم في الذاكرة: {summary}", "running")
            if not self._fast_mode:
                self.settings_manager.play_sound("step")
            self._emit_monitor()
            return True

        if ntype == "process":
            target_var = d.get("targetVar", "ج")
            ok_l, val_l = self._evaluate_operand(d.get("leftOperand", "أ"))
            if not ok_l:
                return self._fail_with_error(val_l, target_node["id"])

            op = d.get("operator", "+")
            result_val = val_l
            if op != "assign":
                ok_r, val_r = self._evaluate_operand(d.get("rightOperand", "ب"))
                if not ok_r:
                    return self._fail_with_error(val_r, target_node["id"])
                if op == "+":
                    result_val = val_l + val_r
                elif op == "-":
                    result_val = val_l - val_r
                elif op == "*":
                    result_val = val_l * val_r
                elif op == "/":
                    if val_r == 0:
                        return self._fail_with_error("لا يمكن القسمة على صفر (0) في الرياضيات!", target_node["id"])
                    result_val = round(val_l / val_r, 2)

            result_val = self._clean_num(result_val)
            self.variables[target_var] = result_val
            self.last_updated_var = target_var
            self.calc_counter += 1

            expr_text = format_process_expr(d, fmt)
            res_text = f"{target_var} = {fmt(result_val)}"

            self.operations_log.append(
                {"num": self.calc_counter, "nodeId": target_node["id"], "text": expr_text}
            )
            self.results_log.append(
                {"num": self.calc_counter, "nodeId": target_node["id"], "text": res_text}
            )

            self._highlight_node(target_node["id"], f"عملية {fmt(self.calc_counter)}", self.calc_counter)
            self.statusChanged.emit(
                "🧮",
                f"العملية ({fmt(self.calc_counter)}): [ {expr_text} ] ⬅️ الناتج: {res_text}",
                "running",
            )
            if not self._fast_mode:
                self.settings_manager.play_sound("step")
            self._emit_monitor()
            return True

        if ntype == "decision":
            self._highlight_node(target_node["id"], "تحقق 🔀", self.transition_count)
            self.statusChanged.emit(
                "🤔",
                f"فحص الشرط: هل ({d.get('leftOperand', 'ج')} {d.get('comparator', '>')} {d.get('rightOperand', '10')}) ؟",
                "running",
            )
            if not self._fast_mode:
                self.settings_manager.play_sound("step")
            return True

        if ntype == "output":
            if d.get("outputType") == "text":
                out_str = d.get("customText", "")
            else:
                vn = d.get("varName", "ج")
                if vn not in self.variables:
                    return self._fail_with_error(f"المتغير ({vn}) المراد طباعته ليس له قيمة بعد!", target_node["id"])
                out_str = f"{vn} = {fmt(self.variables[vn])}"
            self.printed_lines.append(out_str)
            self._highlight_node(target_node["id"], "طباعة 📤", self.transition_count)
            self.statusChanged.emit("📤", f"تمت الطباعة على الشاشة: {out_str}", "running")
            if not self._fast_mode:
                self.settings_manager.play_sound("step")
            self._emit_monitor()
            return True

        if ntype == "connector":
            self._highlight_node(target_node["id"], "●", self.transition_count)
            return True

        if ntype == "end":
            self._highlight_node(target_node["id"], "نهاية ✅", 3)
            self.status = "completed"
            self.auto_timer.stop()
            self.statusChanged.emit("🎉", "اكتمل تنفيذ المخطط الانسيابي بنجاح! أحسنت العمل.", "completed")
            if not self._fast_mode:
                self.settings_manager.play_sound("success")
                self.toastRequested.emit("اكتمل تنفيذ المخطط بنجاح! راجع العمليات والنواتج على اليسار 🎉", "success")
            self.stateChanged.emit(self.status)
            return False

        return True

    def _prepare_next_transition(self):
        graph = self.canvas.export_graph_data()
        nodes = graph.get("nodes", [])
        conns = graph.get("connections", [])
        fmt = self.settings_manager.format_num
        max_steps = int(self.settings_manager.settings.get("maxLoopSteps", 60))

        # الخطوة الأولى: فحص المخطط والوقوف عند البداية
        if self.current_node_id is None:
            ok, payload, err_node = self.validate_graph(graph)
            if not ok:
                self._fail_with_error(payload, err_node)
                return None, None, False
            self.current_node_id = payload["id"]
            self.transition_count = 1
            self._highlight_node(self.current_node_id, "بداية", 0)
            self.statusChanged.emit("▶️", "بدأ تنفيذ المخطط الانسيابي...", "running")
            if not self._fast_mode:
                self.settings_manager.play_sound("step")
            self.stateChanged.emit(self.status)
            return None, None, True

        if self.transition_count > max_steps:
            self._fail_with_error(
                f"توقف تلقائي: دار المخطط أكثر من ({fmt(max_steps)}) خطوة! تحقق من شرط الحلقة التكرارية حتى لا يستمر بلا نهاية."
            )
            return None, None, False

        current_node = next((n for n in nodes if n["id"] == self.current_node_id), None)
        if not current_node:
            return None, None, False

        chosen_conn = None
        if current_node["type"] == "decision":
            d = current_node.get("data") or {}
            ok_l, lv = self._evaluate_operand(d.get("leftOperand", "ج"))
            if not ok_l:
                self._fail_with_error(lv, current_node["id"])
                return None, None, False
            ok_r, rv = self._evaluate_operand(d.get("rightOperand", "10"))
            if not ok_r:
                self._fail_with_error(rv, current_node["id"])
                return None, None, False

            cmp_code = d.get("comparator", ">")
            if cmp_code == ">":
                cond_res = lv > rv
            elif cmp_code == "<":
                cond_res = lv < rv
            elif cmp_code == "==":
                cond_res = lv == rv
            elif cmp_code == ">=":
                cond_res = lv >= rv
            elif cmp_code == "<=":
                cond_res = lv <= rv
            elif cmp_code == "!=":
                cond_res = lv != rv
            else:
                cond_res = False

            branch_port = "yes" if cond_res else "no"
            branch_word = "نعم ✅" if cond_res else "لا ❌"
            self.statusChanged.emit(
                "🔀",
                f"التحقق من الشرط ({fmt(self._clean_num(lv))} {cmp_code} {fmt(self._clean_num(rv))}) ⬅️ النتيجة: {branch_word}",
                "running",
            )
            chosen_conn = next(
                (c for c in conns if c["from"] == current_node["id"] and c.get("fromPort") == branch_port),
                None,
            )
            if not chosen_conn:
                self._fail_with_error(
                    f"فرع ({'نعم' if cond_res else 'لا'}) في شكل القرار غير موصل بأي سهم!",
                    current_node["id"],
                )
                return None, None, False
        elif current_node["type"] != "end":
            chosen_conn = next((c for c in conns if c["from"] == current_node["id"]), None)
            if not chosen_conn:
                self._fail_with_error("هذا الشكل غير موصل بسهم إلى الخطوة التالية!", current_node["id"])
                return None, None, False

        if not chosen_conn:
            return None, None, False

        target_node = next((n for n in nodes if n["id"] == chosen_conn["to"]), None)
        return chosen_conn, target_node, True

    def _step_with_animation(self, continue_auto: bool):
        if self._anim is not None:
            return
        chosen_conn, target_node, ok = self._prepare_next_transition()
        if not ok:
            return
        if chosen_conn is None:
            # وقفنا عند عقدة البداية
            if continue_auto and self.status == "running":
                self.auto_timer.start(self.get_delay_ms())
            return

        conn_item = self.canvas.conn_items.get(chosen_conn["id"])
        if conn_item and not self._fast_mode and conn_item.path().length() > 4.0:
            conn_item.set_active_flow(True)
            self.canvas.runner_dot.setVisible(True)
            self._anim_conn = conn_item
            self._anim_pending_next = (target_node, continue_auto)

            duration = int(min(max(self.get_delay_ms() * 0.55, 220), 620))
            anim = QVariantAnimation(self)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setDuration(duration)
            anim.valueChanged.connect(self._on_anim_value)
            anim.finished.connect(self._on_anim_finished)
            self._anim = anim
            anim.start()
        else:
            self.current_node_id = target_node["id"]
            self.transition_count += 1
            keep = self._execute_node_arrival(target_node)
            self.stateChanged.emit(self.status)
            if keep and continue_auto and self.status == "running":
                self.auto_timer.start(self.get_delay_ms())

    def _on_anim_value(self, val):
        if self._anim_conn is not None:
            path = self._anim_conn.path()
            pt = path.pointAtPercent(max(0.0, min(1.0, float(val))))
            self.canvas.runner_dot.setPos(pt)

    def _on_anim_finished(self):
        if self._anim_conn is not None:
            self._anim_conn.set_active_flow(False)
            self._anim_conn = None
        self.canvas.runner_dot.setVisible(False)
        pending = self._anim_pending_next
        self._anim_pending_next = None
        self._anim = None

        if pending is None or self.status == "idle":
            return
        target_node, continue_auto = pending
        self.current_node_id = target_node["id"]
        self.transition_count += 1
        keep = self._execute_node_arrival(target_node)
        self.stateChanged.emit(self.status)
        if keep and continue_auto and self.status == "running":
            self.auto_timer.start(self.get_delay_ms())

    def _on_auto_tick(self):
        if self.status == "running":
            self._step_with_animation(continue_auto=True)

    def toggle_auto_run(self):
        if self.status == "running":
            self.pause_auto_run()
            return
        if self.status in ("completed", "error"):
            self.reset_execution(show_msg=False)
        self.status = "running"
        self.stateChanged.emit(self.status)
        self._step_with_animation(continue_auto=True)

    def pause_auto_run(self):
        self.auto_timer.stop()
        if self.status == "running":
            self.status = "paused"
            self.statusChanged.emit("⏸️", "تم إيقاف التنفيذ مؤقتاً — اضغط (تشغيل) أو (خطوة) للمتابعة", "")
        self.stateChanged.emit(self.status)

    def step_manual(self):
        self.pause_auto_run()
        if self.status in ("completed", "error"):
            self.reset_execution(show_msg=False)
        self.status = "paused"
        self.stateChanged.emit(self.status)
        self._step_with_animation(continue_auto=False)

    def reset_execution(self, show_msg: bool = True):
        self.auto_timer.stop()
        if self._anim is not None:
            self._anim.stop()
            self._anim = None
        self._anim_conn = None
        self._anim_pending_next = None

        self.reset_state_vars()
        self.canvas.clear_execution_highlights()
        self._emit_monitor()
        self.stateChanged.emit(self.status)
        if show_msg:
            self.statusChanged.emit("✨", "جاهز للرسم والتنفيذ — اضغط مرتين على أي شكل لتعديله", "")

    def run_all_fast(self):
        """تشغيل فوري بدون رسوم متحركة أو أصوات (مفيد للاختبار والمعاينة)."""
        self._fast_mode = True
        self.reset_execution(show_msg=False)
        self.status = "running"
        guard = 0
        while guard < 100 and self.status == "running":
            guard += 1
            chosen_conn, target_node, ok = self._prepare_next_transition()
            if not ok:
                break
            if chosen_conn is None:
                continue
            self.current_node_id = target_node["id"]
            self.transition_count += 1
            keep = self._execute_node_arrival(target_node)
            if not keep:
                break
        self._fast_mode = False
        self.stateChanged.emit(self.status)

    def generate_pseudocode(self, graph: dict) -> list:
        fmt = self.settings_manager.format_num
        nodes = graph.get("nodes", [])
        if not nodes:
            return []
        sorted_nodes = sorted(nodes, key=lambda n: n.get("y", 0))
        steps = []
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
                    v.get("name", "أ") if v.get("mode") == "prompt" else f"{v.get('name', 'أ')} = {fmt(v.get('value', 0))}"
                    for v in (d.get("vars") or [])
                )
                text = f"إدخال القيم: ({vars_txt})"
            elif ntype == "process":
                text = f"احسب العملية: {format_process_expr(d, fmt)}"
            elif ntype == "decision":
                _, label, _ = get_comparator_info(d.get("comparator", ">"))
                text = f"تحقق من الشرط: هل ({fmt(d.get('leftOperand', 'ج'))} {label} {fmt(d.get('rightOperand', '10'))}) ؟ (تفرع نعم / لا)"
            elif ntype == "output":
                if d.get("outputType") == "text":
                    text = f'اطبع العبارة: "{d.get("customText", "")}"'
                else:
                    text = f"اطبع قيمة المتغير ({d.get('varName', 'ج')})"
            elif ntype == "end":
                text = "النهاية"
            else:
                continue
            steps.append(f"{fmt(num)}. {text}")
            num += 1
        return steps
