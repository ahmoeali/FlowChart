"""اللوحة اليسرى: العمليات، النواتج، القيم الحالية، شاشة الطباعة، والخوارزمية النصية."""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class MonitorPanelWidget(QFrame):
    nodeFocusRequested = pyqtSignal(str)

    def __init__(self, format_num_fn, parent=None):
        super().__init__(parent)
        self._format_num = format_num_fn
        self.setProperty("class", "panel")
        self.setFixedWidth(346)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        lay.addWidget(self.tabs)

        # تبويب 1: العمليات والنواتج والقيم الحالية وشاشة الطباعة
        trace_tab = QWidget()
        tl = QVBoxLayout(trace_tab)
        tl.setContentsMargins(10, 10, 10, 10)
        tl.setSpacing(10)

        self.ops_count_lbl = QLabel("0")
        ops_card, self.ops_list = self._build_trace_card("⚙️ العمليات", self.ops_count_lbl)
        self.ops_list.itemClicked.connect(self._on_trace_item_clicked)
        tl.addWidget(ops_card, 3)

        self.res_count_lbl = QLabel("0")
        res_card, self.res_list = self._build_trace_card("📈 النواتج", self.res_count_lbl)
        self.res_list.itemClicked.connect(self._on_trace_item_clicked)
        tl.addWidget(res_card, 3)

        vars_card, self.vars_list = self._build_trace_card("📦 القيم الحالية (الذاكرة)")
        tl.addWidget(vars_card, 3)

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

        self.tabs.addTab(trace_tab, "📊 العمليات والنواتج")

        # تبويب 2: الخوارزمية النصية
        pseudo_tab = QWidget()
        pl = QVBoxLayout(pseudo_tab)
        pl.setContentsMargins(10, 10, 10, 10)
        pcard, self.pseudo_list = self._build_trace_card("📝 خطوات الحل (الخوارزمية النصية)")
        pl.addWidget(pcard, 1)
        self.tabs.addTab(pseudo_tab, "📝 الخوارزمية")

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

    def _on_trace_item_clicked(self, item: QListWidgetItem):
        nid = item.data(Qt.UserRole)
        if nid:
            self.nodeFocusRequested.emit(nid)

    def _populate_trace_list(self, widget: QListWidget, entries: list, empty_text: str):
        fmt = self._format_num
        widget.clear()
        if not entries:
            ph = QListWidgetItem(empty_text)
            ph.setForeground(QColor("#64748b"))
            widget.addItem(ph)
            return
        for idx, entry in enumerate(entries):
            it = QListWidgetItem(f"{fmt(entry['num'])}  |   {entry['text']}")
            it.setData(Qt.UserRole, entry.get("nodeId"))
            if idx == len(entries) - 1:
                it.setBackground(QColor("#fef9c3"))
                it.setForeground(QColor("#854d0e"))
            widget.addItem(it)
        widget.scrollToBottom()

    def update_monitor(self, ops_log: list, results_log: list, variables: dict, last_var, printed: list):
        fmt = self._format_num
        self.ops_count_lbl.setText(fmt(len(ops_log)))
        self.res_count_lbl.setText(fmt(len(results_log)))

        self._populate_trace_list(
            self.ops_list, ops_log, "ستظهر المعادلات المنفذة هنا عند (تشغيل ▶️)"
        )
        self._populate_trace_list(
            self.res_list, results_log, "ستظهر نتائج كل عملية حسابية هنا خطوة بخطوة"
        )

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

    def update_pseudocode(self, steps: list[str]):
        self.pseudo_list.clear()
        if not steps:
            ph = QListWidgetItem("ارسم مخططاً لتظهر خطوات الحل النصية هنا تلقائياً")
            ph.setForeground(QColor("#64748b"))
            self.pseudo_list.addItem(ph)
            return
        for s in steps:
            self.pseudo_list.addItem(QListWidgetItem(s))
