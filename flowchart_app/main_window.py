"""النافذة الرئيسية لتطبيق مُخطِّط — نقطة التجميع (Composition Root) بين الخدمات واللوحات."""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QKeySequence, QPixmap
from PyQt5.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QShortcut,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .canvas_widget import FlowCanvasWidget
from .constants import get_resource_path
from .dialogs.examples_dialog import ExamplesDialog
from .dialogs.node_editor_dialog import NodeEditorDialog
from .dialogs.settings_dialog import SettingsDialog
from .dialogs.student_info_dialog import StudentInfoDialog
from .examples_manager import ExamplesManager
from .executor import FlowExecutor
from .settings_manager import SettingsManager
from .styles import build_stylesheet
from .widgets.monitor_panel import MonitorPanelWidget
from .widgets.shapes_palette import ShapesPaletteWidget
from .widgets.toast_overlay import ToastOverlay


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings_manager = SettingsManager(self)
        self.examples_manager = ExamplesManager()
        self.canvas = FlowCanvasWidget(self.settings_manager, self)
        self.executor = FlowExecutor(self.canvas, self.settings_manager, self)
        self.toast = ToastOverlay(self)
        self._active_node_id = None
        self._suppress_exec_reset = False

        self.setWindowTitle("مُخطِّط — برنامج المخططات الانسيابية التعليمي")
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(1340, 840)

        icon_path = get_resource_path("flowchart_app/assets/icon.ico")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._build_topbar(root)

        workspace = QHBoxLayout()
        workspace.setContentsMargins(12, 12, 12, 12)
        workspace.setSpacing(12)
        root.addLayout(workspace, 1)

        self.shapes_palette = ShapesPaletteWidget(self.settings_manager, self)
        self.shapes_palette.shapeClicked.connect(self.canvas.add_shape_auto)
        workspace.addWidget(self.shapes_palette)

        self._build_canvas_panel(workspace)

        self.monitor_panel = MonitorPanelWidget(self.settings_manager.format_num, self)
        self.monitor_panel.nodeFocusRequested.connect(self.canvas.select_node)
        workspace.addWidget(self.monitor_panel)

        self._wire_signals()

        QShortcut(QKeySequence("Ctrl+Z"), self, self.canvas.undo)
        QShortcut(QKeySequence("Ctrl+Y"), self, self.canvas.redo)

        self._apply_theme_and_settings()
        self._update_student_badge()
        self.monitor_panel.update_monitor([], [], {}, None, [])

        # تحميل آخر مخطط تلقائياً أو المثال الأول الافتراضي
        if not self.canvas.load_autosave_if_exists():
            all_ex = self.examples_manager.get_all_examples()
            if all_ex:
                self._load_graph_safely(all_ex[0]["graph"], push_history=True)

    # ===== خصائص توافقية للاختبارات والأكواد القديمة =====
    @property
    def ops_list(self):
        return self.monitor_panel.ops_list

    @property
    def res_list(self):
        return self.monitor_panel.res_list

    @property
    def vars_list(self):
        return self.monitor_panel.vars_list

    def _wire_signals(self):
        self.executor.statusChanged.connect(self._set_status_pill)
        self.executor.monitorUpdated.connect(self.monitor_panel.update_monitor)
        self.executor.stateChanged.connect(self._update_exec_buttons)
        self.executor.toastRequested.connect(self.show_toast)
        self.executor.nodeSelected.connect(self.canvas.select_node)

        self.canvas.nodeEditRequested.connect(self._open_node_editor)
        self.canvas.selectionChangedCustom.connect(self._on_canvas_selection_changed)
        self.canvas.graphChanged.connect(self._on_graph_changed)
        self.canvas.historyStateChanged.connect(self._update_history_buttons)
        self.canvas.zoomChanged.connect(lambda pct: self.zoom_label.setText(f"{pct}%"))
        self.canvas.toastRequested.connect(self.show_toast)

        self.settings_manager.settingsChanged.connect(self._apply_theme_and_settings)
        self.settings_manager.studentInfoChanged.connect(self._update_student_badge)

    def _build_topbar(self, parent_layout):
        bar = QFrame()
        bar.setObjectName("topBar")
        bar.setFixedHeight(68)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(10)

        logo = QLabel()
        logo.setObjectName("appLogo")
        logo.setFixedSize(44, 44)
        logo.setAlignment(Qt.AlignCenter)
        logo_png = get_resource_path("flowchart_app/assets/icon.png")
        if logo_png.exists():
            pixmap = QPixmap(str(logo_png)).scaled(36, 36, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo.setPixmap(pixmap)
        else:
            logo.setText("💠")
        lay.addWidget(logo)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        app_title = QLabel("مُخطِّط")
        app_title.setObjectName("appTitle")
        self.school_subtitle = QLabel()
        self.school_subtitle.setObjectName("schoolSubtitle")
        title_col.addWidget(app_title)
        title_col.addWidget(self.school_subtitle)
        lay.addLayout(title_col)

        self.student_badge_btn = QPushButton()
        self.student_badge_btn.setObjectName("studentBadgeBtn")
        self.student_badge_btn.setCursor(Qt.PointingHandCursor)
        self.student_badge_btn.setToolTip("اضغط لكتابة اسم الطالب والصف وعنوان الواجب")
        self.student_badge_btn.clicked.connect(self._open_student_info_dialog)
        lay.addWidget(self.student_badge_btn)

        lay.addStretch(1)

        exec_frame = QFrame()
        exec_frame.setObjectName("execGroup")
        ex_lay = QHBoxLayout(exec_frame)
        ex_lay.setContentsMargins(8, 5, 8, 5)
        ex_lay.setSpacing(6)

        self.btn_run = QPushButton("▶️ تشغيل")
        self.btn_run.setObjectName("btnRun")
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.setToolTip("تشغيل المخطط خطوة بخطوة تلقائياً")
        self.btn_run.clicked.connect(self.executor.toggle_auto_run)

        self.btn_step = QPushButton("⏭️ خطوة")
        self.btn_step.setObjectName("btnStep")
        self.btn_step.setCursor(Qt.PointingHandCursor)
        self.btn_step.setToolTip("تنفيذ خطوة واحدة فقط (ممتاز للشرح)")
        self.btn_step.clicked.connect(self.executor.step_manual)

        self.btn_reset = QPushButton("⏹️ إعادة")
        self.btn_reset.setObjectName("btnResetExec")
        self.btn_reset.setCursor(Qt.PointingHandCursor)
        self.btn_reset.setEnabled(False)
        self.btn_reset.setToolTip("إيقاف وإعادة ضبط القيم")
        self.btn_reset.clicked.connect(lambda: self.executor.reset_execution(True))

        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setObjectName("speedSlider")
        self.speed_slider.setRange(1, 5)
        self.speed_slider.setValue(3)
        self.speed_slider.setFixedWidth(78)
        self.speed_slider.setLayoutDirection(Qt.LeftToRight)
        self.speed_slider.setToolTip("التحكم في سرعة التنفيذ")
        self.speed_slider.valueChanged.connect(self.executor.set_speed)

        ex_lay.addWidget(self.btn_run)
        ex_lay.addWidget(self.btn_step)
        ex_lay.addWidget(self.btn_reset)
        ex_lay.addWidget(QLabel("🐢"))
        ex_lay.addWidget(self.speed_slider)
        ex_lay.addWidget(QLabel("🚀"))
        lay.addWidget(exec_frame)

        proj_frame = QFrame()
        proj_frame.setObjectName("toolbarGroup")
        pr_lay = QHBoxLayout(proj_frame)
        pr_lay.setContentsMargins(7, 5, 7, 5)
        pr_lay.setSpacing(5)

        btn_examples = QPushButton("📚 أمثلة جاهزة")
        btn_examples.setObjectName("btnExamples")
        btn_examples.setCursor(Qt.PointingHandCursor)
        btn_examples.clicked.connect(self._open_examples_dialog)

        self.btn_undo = self._make_tool_btn("↩️", "تراجع (Ctrl+Z)", self.canvas.undo)
        self.btn_undo.setEnabled(False)
        self.btn_redo = self._make_tool_btn("↪️", "إعادة (Ctrl+Y)", self.canvas.redo)
        self.btn_redo.setEnabled(False)

        pr_lay.addWidget(btn_examples)
        pr_lay.addWidget(self._make_tool_btn("🏠 جديد", "بدء مخطط جديد", self._new_project))
        pr_lay.addWidget(self._make_tool_btn("📂 فتح", "فتح مشروع محفوظ (.flow)", self._open_project))
        pr_lay.addWidget(self._make_tool_btn("💾 حفظ", "حفظ المشروع (.flow)", self._save_project))
        pr_lay.addWidget(self._make_tool_btn("🖼️ صورة", "حفظ المخطط والنتائج كصورة PNG", self._export_png))
        pr_lay.addWidget(self.btn_undo)
        pr_lay.addWidget(self.btn_redo)
        pr_lay.addWidget(self._make_tool_btn("⚙️", "إعدادات المظهر وإعدادات المعلم", self._open_settings_dialog))
        lay.addWidget(proj_frame)

        parent_layout.addWidget(bar)

    def _make_tool_btn(self, text: str, tooltip: str, slot) -> QPushButton:
        btn = QPushButton(text)
        btn.setProperty("class", "toolBtn")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.clicked.connect(slot)
        return btn

    def _build_canvas_panel(self, workspace_layout):
        panel = QFrame()
        panel.setProperty("class", "panel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.status_pill = QFrame()
        self.status_pill.setObjectName("statusPill")
        self.status_pill.setProperty("mode", "")
        sp_lay = QHBoxLayout(self.status_pill)
        sp_lay.setContentsMargins(12, 5, 12, 5)
        sp_lay.setSpacing(6)
        self.status_emoji = QLabel("✨")
        self.status_text = QLabel("جاهز للرسم والتنفيذ — اضغط مرتين على أي شكل لتعديله")
        self.status_text.setObjectName("statusText")
        self.status_text.setProperty("mode", "")
        self.status_text.setStyleSheet("font-size: 9.5pt; font-weight: 700;")
        sp_lay.addWidget(self.status_emoji)
        sp_lay.addWidget(self.status_text)
        top_row.addWidget(self.status_pill)

        self.quick_bar = QFrame()
        self.quick_bar.setObjectName("quickActionBar")
        qb_lay = QHBoxLayout(self.quick_bar)
        qb_lay.setContentsMargins(6, 3, 6, 3)
        qb_lay.setSpacing(4)
        self.qb_edit = QPushButton("✏️ تعديل")
        self.qb_edit.setProperty("class", "quickBtn")
        self.qb_edit.clicked.connect(lambda: self._selected_node_action("edit"))
        self.qb_cycle = QPushButton("🔄 تغيير العملية")
        self.qb_cycle.setProperty("class", "quickBtn")
        self.qb_cycle.clicked.connect(lambda: self._selected_node_action("cycle"))
        self.qb_del = QPushButton("🗑️ حذف")
        self.qb_del.setProperty("class", "quickBtn quickBtnDanger")
        self.qb_del.clicked.connect(lambda: self._selected_node_action("delete"))
        qb_lay.addWidget(self.qb_edit)
        qb_lay.addWidget(self.qb_cycle)
        qb_lay.addWidget(self.qb_del)
        self.quick_bar.setVisible(False)
        top_row.addWidget(self.quick_bar)

        top_row.addStretch()

        zoom_box = QFrame()
        zoom_box.setObjectName("zoomBox")
        zl = QHBoxLayout(zoom_box)
        zl.setContentsMargins(4, 2, 4, 2)
        zl.setSpacing(2)
        btn_zin = self._make_zoom_btn("+", "تكبير", self.canvas.zoom_in)
        self.zoom_label = QLabel("100%")
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.zoom_label.setFixedWidth(44)
        self.zoom_label.setStyleSheet("font-size: 9pt; font-weight: 800;")
        btn_zout = self._make_zoom_btn("−", "تصغير", self.canvas.zoom_out)
        btn_zrst = self._make_zoom_btn("🎯", "إعادة الحجم الطبيعي", self.canvas.zoom_reset)
        zl.addWidget(btn_zin)
        zl.addWidget(self.zoom_label)
        zl.addWidget(btn_zout)
        zl.addWidget(btn_zrst)
        top_row.addWidget(zoom_box)

        lay.addLayout(top_row)
        lay.addWidget(self.canvas, 1)
        workspace_layout.addWidget(panel, 1)

    def _make_zoom_btn(self, text: str, tooltip: str, slot) -> QPushButton:
        b = QPushButton(text)
        b.setProperty("class", "zoomBtn")
        b.setToolTip(tooltip)
        b.clicked.connect(slot)
        return b

    # ===== معالجة الأحداث =====
    def _on_graph_changed(self):
        # توحيد إعادة ضبط التنفيذ عند أي تعديل في المخطط (Delete / Undo / Redo / تحرير / سحب)
        if not self._suppress_exec_reset and self.executor.status != "idle":
            self.executor.reset_execution(show_msg=True)
        self._update_pseudocode()

    def _load_graph_safely(self, graph_data: dict, push_history: bool = True):
        self._suppress_exec_reset = True
        try:
            self.executor.reset_execution(False)
            self.canvas.load_graph_data(graph_data, push_history=push_history)
        finally:
            self._suppress_exec_reset = False

    def _on_canvas_selection_changed(self, node_item):
        self._active_node_id = node_item.node_id if node_item else None
        if node_item:
            self.quick_bar.setVisible(True)
            self.qb_edit.setVisible(node_item.node_type != "connector")
            self.qb_cycle.setVisible(node_item.node_type in ("process", "decision"))
        else:
            self.quick_bar.setVisible(False)

    def _selected_node_action(self, action: str):
        nid = self._active_node_id
        if not nid:
            return
        if action == "edit":
            self._open_node_editor(nid)
        elif action == "cycle":
            self.canvas.cycle_node_operator(nid)
        elif action == "delete":
            self.canvas.delete_node(nid)

    def _open_node_editor(self, node_id: str):
        node = self.canvas.node_items.get(node_id)
        if not node or node.node_type == "connector":
            return
        dlg = NodeEditorDialog(node.node_type, node.data, self)
        if dlg.exec_() == dlg.Accepted:
            node.data = dlg.data
            node.update()
            self.canvas.save_history_state()
            self.settings_manager.play_sound("pop")
            self.show_toast("تم تحديث الشكل بنجاح ✅", "success")

    def _set_status_pill(self, emoji: str, text: str, mode: str):
        self.status_emoji.setText(emoji)
        self.status_text.setText(text)
        self.status_pill.setProperty("mode", mode)
        self.status_text.setProperty("mode", mode)
        self.status_pill.style().unpolish(self.status_pill)
        self.status_pill.style().polish(self.status_pill)
        self.status_text.style().unpolish(self.status_text)
        self.status_text.style().polish(self.status_text)

    def _update_exec_buttons(self, status: str):
        self.btn_run.setText("⏸️ إيقاف مؤقت" if status == "running" else "▶️ تشغيل")
        self.btn_reset.setEnabled(status != "idle" or len(self.executor.operations_log) > 0)

    def _update_history_buttons(self, can_undo: bool, can_redo: bool):
        self.btn_undo.setEnabled(can_undo)
        self.btn_redo.setEnabled(can_redo)

    def _update_pseudocode(self):
        steps = self.executor.generate_pseudocode(self.canvas.export_graph_data())
        self.monitor_panel.update_pseudocode(steps)

    def _apply_theme_and_settings(self):
        self.setStyleSheet(build_stylesheet(self.settings_manager.settings))
        self.school_subtitle.setText(self.settings_manager.settings.get("schoolName", ""))
        self.shapes_palette.refresh_icons()
        self.canvas.refresh_visuals()
        self._update_pseudocode()

    def _update_student_badge(self):
        info = self.settings_manager.student_info
        name = (info.get("name") or "").strip()
        cls = (info.get("className") or "").strip()
        if name:
            self.student_badge_btn.setText(f"🧑‍🎓 {name}" + (f" ({cls})" if cls else ""))
        else:
            self.student_badge_btn.setText("🧑‍🎓 اسم الطالب: اضغط هنا للتسجيل")

    # ===== النوافذ والملفات =====
    def _new_project(self):
        self._load_graph_safely(
            {"nodes": [{"id": "n_start", "type": "start", "x": 290, "y": 40, "data": {"label": "بداية"}}], "connections": []},
            push_history=True,
        )
        self.show_toast("تم فتح مشروع جديد ووضع شكل (البداية) لك تلقائياً 🏠", "info")

    def _open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "فتح مشروع مخطط انسيابي", "", "FlowChart Files (*.flow *.json)")
        if not path:
            return
        try:
            self._suppress_exec_reset = True
            self.executor.reset_execution(False)
            self.canvas.open_flow_file(path)
            self.show_toast("تم فتح المشروع بنجاح! يمكنك متابعة العمل عليه الآن 📂", "success")
        except Exception:
            self.show_toast("عذراً، هذا الملف غير صالح كملف مخطط انسيابي (.flow)", "error")
        finally:
            self._suppress_exec_reset = False

    def _save_project(self):
        info = self.settings_manager.student_info
        safe = ((info.get("name") + "_") if info.get("name") else "") + (info.get("projectTitle") or "مخطط_انسيابي")
        default_name = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in safe) + ".flow"
        path, _ = QFileDialog.getSaveFileName(self, "حفظ مشروع المخطط الانسيابي", default_name, "FlowChart Files (*.flow)")
        if not path:
            return
        if not path.endswith(".flow"):
            path += ".flow"
        try:
            self.canvas.save_flow_file(path)
            self.show_toast("تم حفظ ملف المشروع بنجاح 💾", "success")
        except Exception as e:
            self.show_toast(f"تعذر حفظ الملف: {e}", "error")

    def _export_png(self):
        if not self.canvas.node_items:
            self.show_toast("المخطط فارغ! ارسم بعض الأشكال أولاً قبل حفظ الصورة.", "error")
            return
        title = (self.settings_manager.student_info.get("projectTitle") or "مخطط_انسيابي").replace(" ", "_")
        path, _ = QFileDialog.getSaveFileName(self, "حفظ المخطط كصورة PNG", f"{title}.png", "PNG Image (*.png)")
        if not path:
            return
        if self.canvas.export_png(path, self.executor.get_state_snapshot()):
            self.show_toast("تم حفظ صورة المخطط والنتائج بنجاح 🖼️", "success")
        else:
            self.show_toast("حدث خطأ أثناء تصدير الصورة", "error")

    def _open_examples_dialog(self):
        dlg = ExamplesDialog(self.examples_manager, self)
        if dlg.exec_() == dlg.Accepted and dlg.selected_example:
            ex = dlg.selected_example
            self._load_graph_safely(ex["graph"], push_history=True)
            self.settings_manager.set_student_info({"projectTitle": ex["title"]})
            self.show_toast(f'تم تحميل "{ex["title"]}" — اضغط (تشغيل ▶️) لتجربته!', "success")

    def _open_student_info_dialog(self):
        dlg = StudentInfoDialog(self.settings_manager, self)
        if dlg.exec_() == dlg.Accepted:
            self.show_toast("تم حفظ بيانات الطالب بنجاح 🧑‍🎓", "success")

    def _open_settings_dialog(self):
        dlg = SettingsDialog(self.settings_manager, self.examples_manager, self.canvas, self.show_toast, self)
        dlg.exec_()

    def show_toast(self, message: str, kind: str = "info", duration_ms: int = 3400):
        self.toast.show_message(message, kind, duration_ms)
