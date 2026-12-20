"""نافذة بيانات الطالب ونافذة الإدخال التفاعلي أثناء التنفيذ."""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)


class StudentInfoDialog(QDialog):
    def __init__(self, settings_manager, parent=None):
        super().__init__(parent)
        self.settings_manager = settings_manager
        self.setWindowTitle("🧑‍🎓 بيانات الطالب والواجب")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        info = settings_manager.student_info

        lbl_name = QLabel("اسم الطالب / الطالبة:")
        lbl_name.setStyleSheet("font-weight: 800;")
        self.edit_name = QLineEdit(info.get("name", ""))
        self.edit_name.setPlaceholderText("مثال: أحمد محمد")
        layout.addWidget(lbl_name)
        layout.addWidget(self.edit_name)

        lbl_class = QLabel("الصف / الفصل:")
        lbl_class.setStyleSheet("font-weight: 800;")
        self.edit_class = QLineEdit(info.get("className", ""))
        self.edit_class.setPlaceholderText("مثال: الثاني الإعدادي - أ")
        layout.addWidget(lbl_class)
        layout.addWidget(self.edit_class)

        lbl_title = QLabel("عنوان المخطط / التمرين:")
        lbl_title.setStyleSheet("font-weight: 800;")
        self.edit_title = QLineEdit(info.get("projectTitle", "مخطط انسيابي"))
        self.edit_title.setPlaceholderText("مثال: مخطط جمع عددين")
        layout.addWidget(lbl_title)
        layout.addWidget(self.edit_title)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("إلغاء")
        btn_cancel.setProperty("class", "btnSecondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("حفظ البيانات ✅")
        btn_save.setProperty("class", "btnPrimary")
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

    def _save(self):
        self.settings_manager.set_student_info(
            {
                "name": self.edit_name.text().strip(),
                "className": self.edit_class.text().strip(),
                "projectTitle": self.edit_title.text().strip() or "مخطط انسيابي",
            }
        )
        self.accept()


class RuntimeInputDialog(QDialog):
    def __init__(self, var_name: str, default_val=0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📥 إدخال قيمة المتغير")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        lbl = QLabel(f"أدخل قيمة المتغير ({var_name}):")
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("font-size: 13pt; font-weight: 800;")
        layout.addWidget(lbl)

        self.spin = QDoubleSpinBox()
        self.spin.setRange(-1_000_000, 1_000_000)
        self.spin.setDecimals(2)
        self.spin.setValue(float(default_val))
        self.spin.setAlignment(Qt.AlignCenter)
        self.spin.setStyleSheet("font-size: 16pt; font-weight: 800; padding: 8px;")
        layout.addWidget(self.spin)

        btn_ok = QPushButton("إدخال ومتابعة التنفيذ ▶️")
        btn_ok.setProperty("class", "btnPrimary")
        btn_ok.clicked.connect(self.accept)
        layout.addWidget(btn_ok)

    def get_value(self) -> float:
        return self.spin.value()
