"""النافذة الرئيسية لتطبيق مُخطِّط (PyQt5)."""

from PyQt5.QtCore import QByteArray, QMimeData, QPoint, QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QBrush, QColor, QDrag, QFont, QKeySequence, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QShortcut,
    QSlider,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .canvas_widget import FlowCanvasWidget
from .constants import DEFAULT_COLORS, SHAPE_DEFS
from .dialogs.examples_dialog import ExamplesDialog
from .dialogs.node_editor_dialog import NodeEditorDialog
from .dialogs.settings_dialog import SettingsDialog
from .dialogs.student_info_dialog import StudentInfoDialog
from .examples_manager import ExamplesManager
from .executor import FlowExecutor
from .settings_manager import SettingsManager
from .styles import build_stylesheet


class ShapeIconWidget(QWidget):
    """أيقونة مصغرة مرسومة بدقة لكل شكل هندسي داخل قائمة الأشكال."""

    def __init__(self, shape_type: str, settings_manager: SettingsManager, parent=None):
        super().__init__(parent)
        self.shape_type = shape_type
        self.settings_manager = settings_manager
        self.setFixedSize(62, 38)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        col_hex = self.settings_manager.settings.get("colors", {}).get(
            self.shape_type, DEFAULT_COLORS.get(self.shape_type, "#2563eb")
        )
        stroke = QColor(col_hex)
        fill = QColor(col_hex)
        fill.setAlphaF(0.18)
        painter.setPen(QPen(stroke, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(QBrush(fill))

        text = ""
        if self.shape_type == "start":
            painter.drawEllipse(QRectF(4, 3, 54, 32))
            text = "بداية"
        elif self.shape_type == "end":
            painter.drawEllipse(QRectF(4, 3, 54, 32))
            text = "نهاية"
        elif self.shape_type == "input":
            poly = QPolygonF([QPointF(13, 4), QPointF(59, 4), QPointF(49, 34), QPointF(3, 34)])
            painter.drawPolygon(poly)
            text = "إدخال"
        elif self.shape_type == "output":
            poly = QPolygonF([QPointF(13, 4), QPointF(59, 4), QPointF(49, 34), QPointF(3, 34)])
            painter.drawPolygon(poly)
            text = "اطبع"
        elif self.shape_type == "process":
            painter.drawRoundedRect(QRectF(4, 4, 54, 30), 4, 4)
            text = "حساب"
        elif self.shape_type == "decision":
            poly = QPolygonF([QPointF(31, 2), QPointF(59, 19), QPointF(31, 36), QPointF(3, 19)])
            painter.drawPolygon(poly)
            text = "شرط؟"
        elif self.shape_type == "connector":
            painter.drawEllipse(QRectF(17, 5, 28, 28))

        if text:
            is_dark = self.settings_manager.settings.get("theme") == "dark"
            painter.setPen(QColor("#f8fafc" if is_dark else "#0f172a"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
            painter.drawText(QRectF(0, 0, 62, 38), Qt.AlignCenter, text)


class ShapePaletteCard(QFrame):
    """بطاقة شكل قابلة للسحب إلى مساحة الرسم أو الضغط لإضافتها تلقائياً."""

    def __init__(self, shape_type: str, title: str, desc: str, settings_manager: SettingsManager, on_click, parent=None):
        super().__init__(parent)
        self.shape_type = shape_type
        self.on_click = on_click
        self._drag_start = None
        self._dragging = False
        self.setProperty("class", "shapePaletteCard")
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip("اسحب إلى مساحة الرسم أو اضغط للإضافة")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 8, 10, 8)
        lay.setSpacing(10)

        self.icon_widget = ShapeIconWidget(shape_type, settings_manager)
        lay.addWidget(self.icon_widget)

        info_lay = QVBoxLayout()
        info_lay.setSpacing(1)
        t_lbl = QLabel(title)
        t_lbl.setStyleSheet("font-size: 9.8pt; font-weight: 800;")
        d_lbl = QLabel(desc)
        d_lbl.setWordWrap(True)
        d_lbl.setStyleSheet("font-size: 8pt; color: #64748b;")
        info_lay.addWidget(t_lbl)
        info_lay.addWidget(d_lbl)
        lay.addLayout(info_lay, 1)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_start = event.pos()
            self._dragging = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton and self._drag_start is not None:
            if (event.pos() - self._drag_start).manhattanLength() > QApplication.startDragDistance():
                self._dragging = True
                drag = QDrag(self)
                mime = QMimeData()
                mime.setData("application/x-flowchart-shape", QByteArray(self.shape_type.encode("utf-8")))
                drag.setMimeData(mime)
                drag.setPixmap(self.icon_widget.grab())
                drag.setHotSpot(QPoint(self.icon_widget.width() // 2, self.icon_widget.height() // 2))
                drag.exec_(Qt.CopyAction)
                self._drag_start = None
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._drag_start is not None and not self._dragging:
            self.on_click(self.shape_type)
        self._drag_start = None
        self._dragging = False
        super().mouseReleaseEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings_manager = SettingsManager(self)
        self.examples_manager = ExamplesManager()
        self.canvas = FlowCanvasWidget(self.settings_manager, self)

        self.setWindowTitle("مُخطِّط — برنامج المخططات الانسيابية التعليمي")
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(1340, 840)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 1. الشريط العلوي
        self._build_topbar(root)

        # 2. مساحة العمل الرئيسية (3 أعمدة: يمين = الأشكال، وسط = الرسم، يسار = النتائج)
        workspace = QHBoxLayout()
        workspace.setContentsMargins(12, 12, 12, 12)
        workspace.setSpacing(12)
        root.addLayout(workspace, 1)

        self._build_shapes_panel(workspace)
        self._build_canvas_panel(workspace)
        self._build_monitor_panel(workspace)

        # محرك التنفيذ
        self.executor = FlowExecutor(self.canvas, self.settings_manager, self)
        self.executor.statusChanged.connect(self._set_status_pill)
        self.executor.monitorUpdated.connect(self._update_monitor_ui)
        self.executor.stateChanged.connect(self._update_exec_buttons)
        self.executor.toastRequested.connect(self.show_toast)
        self.executor.nodeSelected.connect(self.canvas.select_node)

        # ربط إشارات اللوحة والإعدادات
        self.canvas.nodeEditRequested.connect(self._open_node_editor)
        self.canvas.selectionChangedCustom.connect(self._on_canvas_selection_changed)
        self.canvas.graphChanged.connect(self._update_pseudocode)
        self.canvas.historyStateChanged.connect(self._update_history_buttons)
        self.canvas.zoomChanged.connect(lambda pct: self.zoom_label.setText(f"{pct}%"))
        self.canvas.toastRequested.connect(self.show_toast)

        self.settings_manager.settingsChanged.connect(self._apply_theme_and_settings)
        self.settings_manager.studentInfoChanged.connect(self._update_student_badge)

        # اختصارات لوحة المفاتيح
        QShortcut(QKeySequence("Ctrl+Z"), self, self.canvas.undo)
        QShortcut(QKeySequence("Ctrl+Y"), self, self.canvas.redo)

        # شريط الإشعارات العائم (Toast)
        self.toast_label = QLabel(self)
        self.toast_label.setAlignment(Qt.AlignCenter)
        self.toast_label.setVisible(False)
        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)
        self.toast_timer.timeout.connect(lambda: self.toast_label.setVisible(False))

        self._apply_theme_and_settings()
        self._update_student_badge()
        self._update_monitor_ui([], [], {}, None, [])

        # تحميل آخر مخطط تلقائياً أو المثال الأول الافتراضي
        if not self.canvas.load_autosave_if_exists():
            all_ex = self.examples_manager.get_all_examples()
            if all_ex:
                self.canvas.load_graph_data(all_ex[0]["graph"], push_history=True)

    # ===== بناء الشريط العلوي =====
    def _build_topbar(self, parent_layout):
        bar = QFrame()
        bar.setObjectName("topBar")
        bar.setFixedHeight(68)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(10)

        # الهوية ومعلومات المدرسة والطالب
        logo = QLabel("💠")
        logo.setObjectName("appLogo")
        logo.setFixedSize(44, 44)
        logo.setAlignment(Qt.AlignCenter)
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

        # مجموعة التنفيذ
        exec_frame = QFrame()
        exec_frame.setObjectName("execGroup")
        ex_lay = QHBoxLayout(exec_frame)
        ex_lay.setContentsMargins(8, 5, 8, 5)
        ex_lay.setSpacing(6)

        self.btn_run = QPushButton("▶️ تشغيل")
        self.btn_run.setObjectName("btnRun")
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.setToolTip("تشغيل المخطط خطوة بخطوة تلقائياً")
        self.btn_run.clicked.connect(lambda: self.executor.toggle_auto_run())

        self.btn_step = QPushButton("⏭️ خطوة")
        self.btn_step.setObjectName("btnStep")
        self.btn_step.setCursor(Qt.PointingHandCursor)
        self.btn_step.setToolTip("تنفيذ خطوة واحدة فقط (ممتاز للشرح)")
        self.btn_step.clicked.connect(lambda: self.executor.step_manual())

        self.btn_reset = QPushButton("⏹️ إعادة")
        self.btn_reset.setObjectName("btnResetExec")
        self.btn_reset.setCursor(Qt.PointingHandCursor)
        self.btn_reset.setEnabled(False)
        self.btn_reset.setToolTip("إيقاف وإعادة ضبط القيم")
        self.btn_reset.clicked.connect(lambda: self.executor.reset_execution(True))

        lbl_slow = QLabel("🐢")
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setObjectName("speedSlider")
        self.speed_slider.setRange(1, 5)
        self.speed_slider.setValue(3)
        self.speed_slider.setFixedWidth(78)
        self.speed_slider.setLayoutDirection(Qt.LeftToRight)
        self.speed_slider.setToolTip("التحكم في سرعة التنفيذ")
        self.speed_slider.valueChanged.connect(lambda v: self.executor.set_speed(v))
        lbl_fast = QLabel("🚀")

        ex_lay.addWidget(self.btn_run)
        ex_lay.addWidget(self.btn_step)
        ex_lay.addWidget(self.btn_reset)
        ex_lay.addWidget(lbl_slow)
        ex_lay.addWidget(self.speed_slider)
        ex_lay.addWidget(lbl_fast)
        lay.addWidget(exec_frame)

        # مجموعة المشروع
        proj_frame = QFrame()
        proj_frame.setObjectName("toolbarGroup")
        pr_lay = QHBoxLayout(proj_frame)
        pr_lay.setContentsMargins(7, 5, 7, 5)
        pr_lay.setSpacing(5)

        btn_examples = QPushButton("📚 أمثلة جاهزة")
        btn_examples.setObjectName("btnExamples")
        btn_examples.setCursor(Qt.PointingHandCursor)
        btn_examples.clicked.connect(self._open_examples_dialog)

        btn_new = self._make_tool_btn("🏠 جديد", "بدء مخطط جديد", self._new_project)
        btn_open = self._make_tool_btn("📂 فتح", "فتح مشروع محفوظ (.flow)", self._open_project)
        btn_save = self._make_tool_btn("💾 حفظ", "حفظ المشروع (.flow)", self._save_project)
        btn_png = self._make_tool_btn("🖼️ صورة", "حفظ المخطط والنتائج كصورة PNG", self._export_png)
        self.btn_undo = self._make_tool_btn("↩️", "تراجع (Ctrl+Z)", self.canvas.undo)
        self.btn_undo.setEnabled(False)
        self.btn_redo = self._make_tool_btn("↪️", "إعادة (Ctrl+Y)", self.canvas.redo)
        self.btn_redo.setEnabled(False)
        btn_settings = self._make_tool_btn("⚙️", "إعدادات المظهر وإعدادات المعلم", self._open_settings_dialog)

        pr_lay.addWidget(btn_examples)
        pr_lay.addWidget(btn_new)
        pr_lay.addWidget(btn_open)
        pr_lay.addWidget(btn_save)
        pr_lay.addWidget(btn_png)
        pr_lay.addWidget(self.btn_undo)
        pr_lay.addWidget(self.btn_redo)
        pr_lay.addWidget(btn_settings)
        lay.addWidget(proj_frame)

        parent_layout.addWidget(bar)

    def _make_tool_btn(self, text: str, tooltip: str, slot) -> QPushButton:
        btn = QPushButton(text)
        btn.setProperty("class", "toolBtn")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.clicked.connect(slot)
        return btn

    # ===== بناء اللوحة اليمنى (قائمة الأشكال) =====
    def _build_shapes_panel(self, workspace_layout):
        panel = QFrame()
        panel.setProperty("class", "panel")
        panel.setFixedWidth(242)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        header = QFrame()
        header.setProperty("class", "panelHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 10, 14, 10)
        t = QLabel("📐 الأشكال")
        t.setProperty("class", "panelTitle")
        s = QLabel("اسحب أو اضغط")
        s.setProperty("class", "panelSub")
        hl.addWidget(t)
        hl.addStretch()
        hl.addWidget(s)
        lay.addWidget(header)

        scroll_widget = QWidget()
        sl = QVBoxLayout(scroll_widget)
        sl.setContentsMargins(10, 10, 10, 10)
        sl.setSpacing(8)

        self.palette_cards = []
        for shape_type, title, desc in SHAPE_DEFS:
            card = ShapePaletteCard(shape_type, title, desc, self.settings_manager, self._on_palette_click)
            self.palette_cards.append(card)
            sl.addWidget(card)
        sl.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(scroll_widget)
        lay.addWidget(scroll, 1)

        tip_box = QFrame()
        tip_box.setObjectName("helperTipBox")
        tl = QVBoxLayout(tip_box)
        tl.setContentsMargins(10, 8, 10, 8)
        tip_title = QLabel("💡 كيف تستخدم البرنامج؟")
        tip_title.setStyleSheet("color: #2563eb; font-weight: 800; font-size: 9pt;")
        tip_body = QLabel(
            "1. اسحب الشكل إلى الوسط (أو اضغط عليه).\n"
            "2. اضغط مرتين على الشكل لتعديل العملية.\n"
            "3. اسحب من النقطة الدائرية لتوصيل سهم."
        )
        tip_body.setWordWrap(True)
        tip_body.setStyleSheet("font-size: 8.5pt; line-height: 1.4;")
        tl.addWidget(tip_title)
        tl.addWidget(tip_body)

        tip_wrap = QVBoxLayout()
        tip_wrap.setContentsMargins(10, 4, 10, 10)
        tip_wrap.addWidget(tip_box)
        lay.addLayout(tip_wrap)

        workspace_layout.addWidget(panel)

    # ===== بناء اللوحة الوسطى (مساحة الرسم) =====
    def _build_canvas_panel(self, workspace_layout):
        panel = QFrame()
        panel.setProperty("class", "panel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        # شريط الحالة والتكبير أعلى مساحة الرسم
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

        # شريط الإجراءات السريع عند تحديد شكل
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
        btn_zin = QPushButton("+")
        btn_zin.setProperty("class", "zoomBtn")
        btn_zin.setToolTip("تكبير")
        btn_zin.clicked.connect(lambda: self.canvas.zoom_in())
        self.zoom_label = QLabel("100%")
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.zoom_label.setFixedWidth(44)
        self.zoom_label.setStyleSheet("font-size: 9pt; font-weight: 800;")
        btn_zout = QPushButton("−")
        btn_zout.setProperty("class", "zoomBtn")
        btn_zout.setToolTip("تصغير")
        btn_zout.clicked.connect(lambda: self.canvas.zoom_out())
        btn_zrst = QPushButton("🎯")
        btn_zrst.setProperty("class", "zoomBtn")
        btn_zrst.setToolTip("إعادة الحجم الطبيعي")
        btn_zrst.clicked.connect(lambda: self.canvas.zoom_reset())
        zl.addWidget(btn_zin)
        zl.addWidget(self.zoom_label)
        zl.addWidget(btn_zout)
        zl.addWidget(btn_zrst)
        top_row.addWidget(zoom_box)

        lay.addLayout(top_row)

        lay.addWidget(self.canvas, 1)

        workspace_layout.addWidget(panel, 1)

    # ===== بناء اللوحة اليسرى (العمليات والنواتج والقيم الحالية والخوارزمية) =====
    def _build_monitor_panel(self, workspace_layout):
        panel = QFrame()
        panel.setProperty("class", "panel")
        panel.setFixedWidth(346)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)

        self.left_tabs = QTabWidget()
        lay.addWidget(self.left_tabs)

        # تبويب 1: العمليات والنواتج والقيم الحالية وشاشة الطباعة
        trace_tab = QWidget()
        tl = QVBoxLayout(trace_tab)
        tl.setContentsMargins(10, 10, 10, 10)
        tl.setSpacing(10)

        # 1. العمليات
        self.ops_count_lbl = QLabel("0")
        ops_card, self.ops_list = self._build_trace_card("⚙️ العمليات", self.ops_count_lbl)
        self.ops_list.itemClicked.connect(self._on_trace_item_clicked)
        tl.addWidget(ops_card, 3)

        # 2. النواتج
        self.res_count_lbl = QLabel("0")
        res_card, self.res_list = self._build_trace_card("📈 النواتج", self.res_count_lbl)
        self.res_list.itemClicked.connect(self._on_trace_item_clicked)
        tl.addWidget(res_card, 3)

        # 3. القيم الحالية
        vars_card, self.vars_list = self._build_trace_card("📦 القيم الحالية (الذاكرة)")
        tl.addWidget(vars_card, 3)

        # 4. شاشة الطباعة
        out_card = QFrame()
        out_card.setProperty("class", "monitorCard")
        ol = QVBoxLayout(out_card)
        ol.setContentsMargins(0, 0, 0, 0)
        ol.setSpacing(0)
        oh = QFrame()
        oh.setProperty("class", "monitorCardHeader")
        ohl = QHBoxLayout(oh)
        ohl.setContentsMargins(10, 6, 10, 6)
        ot = QLabel("🖥️ شاشة الطباعة")
        ot.setStyleSheet("font-size: 10pt; font-weight: 800;")
        ohl.addWidget(ot)
        ol.addWidget(oh)
        self.screen_output_box = QTextEdit()
        self.screen_output_box.setObjectName("screenOutputBox")
        self.screen_output_box.setReadOnly(True)
        self.screen_output_box.setFixedHeight(78)
        ol.addWidget(self.screen_output_box)
        tl.addWidget(out_card)

        self.left_tabs.addTab(trace_tab, "📊 العمليات والنواتج")

        # تبويب 2: خطوات الخوارزمية
        pseudo_tab = QWidget()
        pl = QVBoxLayout(pseudo_tab)
        pl.setContentsMargins(10, 10, 10, 10)
        pcard, self.pseudo_list = self._build_trace_card("📝 خطوات الحل (الخوارزمية النصية)")
        pl.addWidget(pcard, 1)
        self.left_tabs.addTab(pseudo_tab, "📝 الخوارزمية")

        workspace_layout.addWidget(panel)

    def _build_trace_card(self, title: str, badge_label: QLabel = None):
        card = QFrame()
        card.setProperty("class", "monitorCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        header = QFrame()
        header.setProperty("class", "monitorCardHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(10, 6, 10, 6)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-size: 10pt; font-weight: 800;")
        hl.addWidget(lbl)
        hl.addStretch()
        if badge_label is not None:
            badge_label.setStyleSheet("font-size: 9pt; font-weight: 800; color: #64748b;")
            hl.addWidget(badge_label)
        lay.addWidget(header)

        lst = QListWidget()
        lst.setProperty("class", "traceList")
        lst.setLayoutDirection(Qt.RightToLeft)
        lay.addWidget(lst, 1)
        return card, lst

    # ===== الأحداث والتفاعلات =====
    def _on_palette_click(self, shape_type: str):
        self.canvas.add_shape_auto(shape_type)

    def _on_canvas_selection_changed(self, node_item):
        self._active_node_id = node_item.node_id if node_item else None
        if node_item:
            self.quick_bar.setVisible(True)
            self.qb_edit.setVisible(node_item.node_type != "connector")
            self.qb_cycle.setVisible(node_item.node_type in ("process", "decision"))
        else:
            self.quick_bar.setVisible(False)

    def _selected_node_action(self, action: str):
        nid = getattr(self, "_active_node_id", None)
        if not nid:
            return
        if action == "edit":
            self._open_node_editor(nid)
        elif action == "cycle":
            self.canvas.cycle_node_operator(nid)
        elif action == "delete":
            self.executor.reset_execution(False)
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

    def _on_trace_item_clicked(self, item: QListWidgetItem):
        nid = item.data(Qt.UserRole)
        if nid:
            self.canvas.select_node(nid)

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
        if status == "running":
            self.btn_run.setText("⏸️ إيقاف مؤقت")
        else:
            self.btn_run.setText("▶️ تشغيل")
        self.btn_reset.setEnabled(status != "idle" or len(self.executor.operations_log) > 0)

    def _update_history_buttons(self, can_undo: bool, can_redo: bool):
        self.btn_undo.setEnabled(can_undo)
        self.btn_redo.setEnabled(can_redo)

    def _update_monitor_ui(self, ops_log: list, results_log: list, variables: dict, last_var, printed: list):
        fmt = self.settings_manager.format_num
        self.ops_count_lbl.setText(fmt(len(ops_log)))
        self.res_count_lbl.setText(fmt(len(results_log)))

        self.ops_list.clear()
        if not ops_log:
            ph = QListWidgetItem("ستظهر المعادلات المنفذة هنا عند (تشغيل ▶️)")
            ph.setForeground(QColor("#64748b"))
            self.ops_list.addItem(ph)
        else:
            for idx, op in enumerate(ops_log):
                it = QListWidgetItem(f"{fmt(op['num'])}  |   {op['text']}")
                it.setData(Qt.UserRole, op.get("nodeId"))
                if idx == len(ops_log) - 1:
                    it.setBackground(QColor("#fef9c3"))
                    it.setForeground(QColor("#854d0e"))
                self.ops_list.addItem(it)
            self.ops_list.scrollToBottom()

        self.res_list.clear()
        if not results_log:
            ph = QListWidgetItem("ستظهر نتائج كل عملية حسابية هنا خطوة بخطوة")
            ph.setForeground(QColor("#64748b"))
            self.res_list.addItem(ph)
        else:
            for idx, res in enumerate(results_log):
                it = QListWidgetItem(f"{fmt(res['num'])}  |   {res['text']}")
                it.setData(Qt.UserRole, res.get("nodeId"))
                if idx == len(results_log) - 1:
                    it.setBackground(QColor("#fef9c3"))
                    it.setForeground(QColor("#854d0e"))
                self.res_list.addItem(it)
            self.res_list.scrollToBottom()

        self.vars_list.clear()
        if not variables:
            ph = QListWidgetItem("لا توجد متغيرات في الذاكرة بعد")
            ph.setForeground(QColor("#64748b"))
            self.vars_list.addItem(ph)
        else:
            for k, v in variables.items():
                prefix = "⬅️" if k == last_var else "●"
                it = QListWidgetItem(f"{prefix}  |   {k} = {fmt(v)}")
                if k == last_var:
                    it.setBackground(QColor("#dcfce7"))
                    it.setForeground(QColor("#065f46"))
                self.vars_list.addItem(it)

        if not printed:
            self.screen_output_box.setHtml('<span style="color:#64748b;">بانتظار أمر (اطبع)...</span>')
        else:
            lines_html = "".join(f"<div>🖥️ {line}</div>" for line in printed)
            self.screen_output_box.setHtml(lines_html)

    def _update_pseudocode(self):
        steps = self.executor.generate_pseudocode(self.canvas.export_graph_data())
        self.pseudo_list.clear()
        if not steps:
            ph = QListWidgetItem("ارسم مخططاً لتظهر خطوات الحل النصية هنا تلقائياً")
            ph.setForeground(QColor("#64748b"))
            self.pseudo_list.addItem(ph)
            return
        for s in steps:
            self.pseudo_list.addItem(QListWidgetItem(s))

    def _apply_theme_and_settings(self):
        self.setStyleSheet(build_stylesheet(self.settings_manager.settings))
        self.school_subtitle.setText(self.settings_manager.settings.get("schoolName", ""))
        for card in self.palette_cards:
            card.icon_widget.update()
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
        self.executor.reset_execution(False)
        self.canvas.load_graph_data(
            {"nodes": [{"id": "n_start", "type": "start", "x": 290, "y": 40, "data": {"label": "بداية"}}], "connections": []},
            push_history=True,
        )
        self.show_toast("تم فتح مشروع جديد ووضع شكل (البداية) لك تلقائياً 🏠", "info")

    def _open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "فتح مشروع مخطط انسيابي", "", "FlowChart Files (*.flow *.json)")
        if not path:
            return
        try:
            self.executor.reset_execution(False)
            self.canvas.open_flow_file(path)
            self.show_toast("تم فتح المشروع بنجاح! يمكنك متابعة العمل عليه الآن 📂", "success")
        except Exception:
            self.show_toast("عذراً، هذا الملف غير صالح كملف مخطط انسيابي (.flow)", "error")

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
            self.executor.reset_execution(False)
            self.canvas.load_graph_data(ex["graph"], push_history=True)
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
        border_col = {"success": "#10b981", "error": "#ef4444"}.get(kind, "#f59e0b")
        icon = {"success": "🎉", "error": "⚠️"}.get(kind, "💡")
        self.toast_label.setText(f"{icon}  {message}")
        self.toast_label.setStyleSheet(
            f"background-color: #1e293b; color: #ffffff; padding: 10px 20px; border-radius: 12px;"
            f"font-size: 10pt; font-weight: 800; border-right: 6px solid {border_col};"
        )
        self.toast_label.adjustSize()
        x = (self.width() - self.toast_label.width()) // 2
        y = self.height() - self.toast_label.height() - 24
        self.toast_label.move(max(12, x), max(12, y))
        self.toast_label.setVisible(True)
        self.toast_label.raise_()
        self.toast_timer.start(duration_ms)
