"""نافذة الأمثلة والتمارين الجاهزة من المنهج."""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class ExamplesDialog(QDialog):
    def __init__(self, examples_manager, parent=None):
        super().__init__(parent)
        self.examples_manager = examples_manager
        self.selected_example = None

        self.setWindowTitle("📚 أمثلة وتمارين المنهج الجاهزة")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumSize(640, 440)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        desc = QLabel("اختر أي مثال ليتم رسمه فوراً على اللوحة، ويمكنك تشغيله أو تعديل العمليات بداخله بحرية:")
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 10pt; font-weight: 600;")
        root.addWidget(desc)

        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.grid_widget)
        root.addWidget(scroll, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_close = QPushButton("إغلاق")
        btn_close.setProperty("class", "btnSecondary")
        btn_close.clicked.connect(self.reject)
        footer.addWidget(btn_close)
        root.addLayout(footer)

        self._render_cards()

    def _render_cards(self):
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        all_ex = self.examples_manager.get_all_examples()
        for idx, ex in enumerate(all_ex):
            card = QFrame()
            card.setProperty("class", "exampleCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 12, 14, 12)
            cl.setSpacing(6)

            badge = QLabel(ex.get("badge", "مثال"))
            badge.setStyleSheet(
                "background-color: #dbeafe; color: #1e40af; padding: 2px 10px; border-radius: 9px; font-size: 8.5pt; font-weight: 800;"
            )
            cl.addWidget(badge, alignment=Qt.AlignRight)

            title = QLabel(ex.get("title", ""))
            title.setWordWrap(True)
            title.setStyleSheet("font-size: 11pt; font-weight: 800;")
            cl.addWidget(title)

            d_lbl = QLabel(ex.get("description", ""))
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet("font-size: 9pt; color: #475569;")
            cl.addWidget(d_lbl, 1)

            bottom = QHBoxLayout()
            btn_open = QPushButton("فتح المثال ⬅️")
            btn_open.setProperty("class", "btnPrimary")
            btn_open.clicked.connect(lambda _c, e=ex: self._choose(e))
            bottom.addWidget(btn_open)

            if ex.get("isCustom"):
                btn_del = QPushButton("حذف")
                btn_del.setProperty("class", "btnSecondary")
                btn_del.setStyleSheet("color: #dc2626; border-color: #fca5a5;")
                btn_del.clicked.connect(lambda _c, eid=ex["id"]: self._delete_custom(eid))
                bottom.addWidget(btn_del)

            cl.addLayout(bottom)
            self.grid_layout.addWidget(card, idx // 2, idx % 2)

    def _choose(self, ex: dict):
        self.selected_example = ex
        self.accept()

    def _delete_custom(self, ex_id: str):
        self.examples_manager.delete_teacher_example(ex_id)
        self._render_cards()
