"""منسق التنفيذ (Qt Orchestrator) يربط FlowInterpreter النقي بالرسوم المتحركة والمؤقت وإشارات الواجهة."""

from typing import Optional

from PyQt5.QtCore import QObject, QTimer, QVariantAnimation, pyqtSignal

from .dialogs.student_info_dialog import RuntimeInputDialog
from .domain.expressions import generate_pseudocode as domain_generate_pseudocode
from .domain.interpreter import FixedDefaultInputProvider, FlowInterpreter
from .domain.models import StepOutcome


class QtInputProvider:
    """محوّل يربط بروتوكول InputProvider بنافذة RuntimeInputDialog في PyQt5."""

    def __init__(self, parent_widget_fn, pause_timer_fn):
        self._parent_widget_fn = parent_widget_fn
        self._pause_timer_fn = pause_timer_fn

    def request_value(self, var_name: str, default: float) -> Optional[float]:
        self._pause_timer_fn()
        dlg = RuntimeInputDialog(var_name, default, self._parent_widget_fn())
        if dlg.exec_() == dlg.Accepted:
            return dlg.get_value()
        return None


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
        self.interpreter = FlowInterpreter()
        self.input_provider = QtInputProvider(lambda: self.canvas.window(), self._stop_timer)
        self.speed_value = 3  # 1 (بطيء) .. 5 (سريع)

        self.auto_timer = QTimer(self)
        self.auto_timer.setSingleShot(True)
        self.auto_timer.timeout.connect(self._on_auto_tick)

        self._anim = None
        self._anim_conn = None
        self._anim_pending_next = None

    # ===== خصائص توافقية للقراءة =====
    @property
    def status(self) -> str:
        return self.interpreter.status

    @property
    def operations_log(self) -> list:
        return self.interpreter.operations_log

    @property
    def results_log(self) -> list:
        return self.interpreter.results_log

    @property
    def variables(self) -> dict:
        return self.interpreter.variables

    @property
    def printed_lines(self) -> list:
        return self.interpreter.printed_lines

    def get_state_snapshot(self) -> dict:
        return self.interpreter.snapshot()

    def set_speed(self, val: int):
        self.speed_value = max(1, min(5, int(val)))

    def get_delay_ms(self) -> int:
        return {1: 1700, 2: 1350, 3: 1000, 4: 680, 5: 400}.get(self.speed_value, 1000)

    def _stop_timer(self):
        self.auto_timer.stop()

    def _emit_monitor(self):
        self.monitorUpdated.emit(
            self.interpreter.operations_log,
            self.interpreter.results_log,
            self.interpreter.variables,
            self.interpreter.last_updated_var,
            self.interpreter.printed_lines,
        )

    def _highlight_node(self, node_id: str, badge_text: str, color_idx: int):
        for item in self.canvas.node_items.values():
            if item.is_executing:
                item.set_exec_state(False, True, "", color_idx)
        target = self.canvas.node_items.get(node_id)
        if target:
            target.set_exec_state(True, True, badge_text, color_idx)

    def _apply_outcome(self, outcome: StepOutcome, fast_mode: bool = False):
        if outcome.highlight_node_id:
            self._highlight_node(
                outcome.highlight_node_id,
                outcome.highlight_badge,
                outcome.highlight_color_idx,
            )
        if outcome.status_text:
            self.statusChanged.emit(outcome.status_emoji, outcome.status_text, outcome.status_mode)
        if outcome.error_node_id:
            self.nodeSelected.emit(outcome.error_node_id)
        if outcome.monitor_dirty:
            self._emit_monitor()
        if not fast_mode:
            if outcome.sound_kind:
                self.settings_manager.play_sound(outcome.sound_kind)
            if outcome.toast_message:
                self.toastRequested.emit(outcome.toast_message, outcome.toast_kind)
        if outcome.status in ("error", "completed", "paused"):
            self.auto_timer.stop()
        self.stateChanged.emit(self.interpreter.status)

    def _commit_arrival(self, target_node: dict, continue_auto: bool, fast_mode: bool = False) -> bool:
        provider = FixedDefaultInputProvider() if fast_mode else self.input_provider
        outcome = self.interpreter.execute_arrival(
            target_node,
            provider,
            self.settings_manager.format_num,
        )
        self._apply_outcome(outcome, fast_mode=fast_mode)
        if not fast_mode and outcome.keep_running and continue_auto and self.interpreter.status == "running":
            self.auto_timer.start(self.get_delay_ms())
        return outcome.keep_running

    def _step_with_animation(self, continue_auto: bool):
        if self._anim is not None:
            return
        max_steps = int(self.settings_manager.settings.get("maxLoopSteps", 60))
        trans = self.interpreter.prepare_next_transition(
            self.canvas.export_graph_data(),
            max_steps=max_steps,
            fmt_fn=self.settings_manager.format_num,
        )
        if not trans.ok:
            self._apply_outcome(trans)
            return
        if trans.chosen_connection is None:
            # وقفنا عند عقدة البداية
            self._apply_outcome(trans)
            if continue_auto and self.interpreter.status == "running":
                self.auto_timer.start(self.get_delay_ms())
            return

        if trans.status_text:
            self.statusChanged.emit(trans.status_emoji, trans.status_text, trans.status_mode)

        conn_item = self.canvas.conn_items.get(trans.chosen_connection["id"])
        if conn_item and conn_item.path().length() > 4.0:
            conn_item.set_active_flow(True)
            self.canvas.runner_dot.setVisible(True)
            self._anim_conn = conn_item
            self._anim_pending_next = (trans.target_node, continue_auto)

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
            self._commit_arrival(trans.target_node, continue_auto)

    def _on_anim_value(self, val):
        if self._anim_conn is not None:
            pt = self._anim_conn.path().pointAtPercent(max(0.0, min(1.0, float(val))))
            self.canvas.runner_dot.setPos(pt)

    def _on_anim_finished(self):
        if self._anim_conn is not None:
            self._anim_conn.set_active_flow(False)
            self._anim_conn = None
        self.canvas.runner_dot.setVisible(False)
        pending = self._anim_pending_next
        self._anim_pending_next = None
        self._anim = None

        if pending is None or self.interpreter.status == "idle":
            return
        target_node, continue_auto = pending
        self._commit_arrival(target_node, continue_auto)

    def _on_auto_tick(self):
        if self.interpreter.status == "running":
            self._step_with_animation(continue_auto=True)

    def toggle_auto_run(self):
        if self.interpreter.status == "running":
            self.pause_auto_run()
            return
        if self.interpreter.status in ("completed", "error"):
            self.reset_execution(show_msg=False)
        self.interpreter.status = "running"
        self.stateChanged.emit(self.interpreter.status)
        self._step_with_animation(continue_auto=True)

    def pause_auto_run(self):
        self.auto_timer.stop()
        if self.interpreter.status == "running":
            self.interpreter.status = "paused"
            self.statusChanged.emit("⏸️", "تم إيقاف التنفيذ مؤقتاً — اضغط (تشغيل) أو (خطوة) للمتابعة", "")
        self.stateChanged.emit(self.interpreter.status)

    def step_manual(self):
        self.pause_auto_run()
        if self.interpreter.status in ("completed", "error"):
            self.reset_execution(show_msg=False)
        self.interpreter.status = "paused"
        self.stateChanged.emit(self.interpreter.status)
        self._step_with_animation(continue_auto=False)

    def reset_execution(self, show_msg: bool = True):
        self.auto_timer.stop()
        if self._anim is not None:
            self._anim.stop()
            self._anim = None
        self._anim_conn = None
        self._anim_pending_next = None

        self.interpreter.reset()
        self.canvas.clear_execution_highlights()
        self._emit_monitor()
        self.stateChanged.emit(self.interpreter.status)
        if show_msg:
            self.statusChanged.emit("✨", "جاهز للرسم والتنفيذ — اضغط مرتين على أي شكل لتعديله", "")

    def run_all_fast(self):
        """تشغيل فوري بدون رسوم متحركة أو أصوات (يحترم maxLoopSteps)."""
        self.reset_execution(show_msg=False)
        self.interpreter.status = "running"
        max_steps = int(self.settings_manager.settings.get("maxLoopSteps", 60))
        graph = self.canvas.export_graph_data()
        fmt = self.settings_manager.format_num

        guard = 0
        limit = max_steps + 5
        while guard < limit and self.interpreter.status == "running":
            guard += 1
            trans = self.interpreter.prepare_next_transition(graph, max_steps=max_steps, fmt_fn=fmt)
            if not trans.ok:
                self._apply_outcome(trans, fast_mode=True)
                break
            if trans.chosen_connection is None:
                self._apply_outcome(trans, fast_mode=True)
                continue
            keep = self._commit_arrival(trans.target_node, continue_auto=False, fast_mode=True)
            if not keep:
                break
        self.stateChanged.emit(self.interpreter.status)

    def generate_pseudocode(self, graph: dict) -> list:
        return domain_generate_pseudocode(graph, self.settings_manager.format_num)
