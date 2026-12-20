"""المحرر المرئي الذكي للأشكال (يمنع الأخطاء الإملائية وانعكاس رموز المقارنة)."""

import copy

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..constants import (
    COMMON_VARS,
    COMPARATORS,
    OPERATORS,
    get_comparator_info,
    get_decision_visual_glyph,
    get_operator_symbol,
)


class NodeEditorDialog(QDialog):
    def __init__(self, node_type: str, node_data: dict, parent=None):
        super().__init__(parent)
        self.node_type = node_type
        self.data = copy.deepcopy(node_data or {})
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(540)

        titles = {
            "start": "🟢 تعديل شكل البداية",
            "end": "🔴 تعديل شكل النهاية",
            "input": "📥 تعديل شكل الإدخال (قيم المتغيرات)",
            "process": "🧮 المحرر الذكي للعملية الحسابية",
            "decision": "🔀 المحرر الذكي للقرار / الشرط",
            "output": "📤 تعديل شكل الطباعة / الإخراج",
        }
        self.setWindowTitle(titles.get(node_type, "✏️ تعديل الشكل"))

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(14)

        self.body_widget = QWidget()
        self.body_layout = QVBoxLayout(self.body_widget)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(12)
        main_layout.addWidget(self.body_widget)

        if node_type in ("start", "end"):
            self._build_simple_editor()
        elif node_type == "input":
            self._build_input_editor()
        elif node_type == "process":
            self._build_process_editor()
        elif node_type == "decision":
            self._build_decision_editor()
        elif node_type == "output":
            self._build_output_editor()

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("إلغاء")
        btn_cancel.setProperty("class", "btnSecondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("حفظ التعديل ✅")
        btn_save.setProperty("class", "btnPrimary")
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        main_layout.addLayout(btn_row)

    def _on_save(self):
        if self.node_type in ("start", "end"):
            default_lbl = "بداية" if self.node_type == "start" else "نهاية"
            self.data["label"] = self.simple_edit.text().strip() or default_lbl
        elif self.node_type == "output":
            self.data["customText"] = self.out_text_edit.text()
        self.accept()

    # 1. البداية / النهاية
    def _build_simple_editor(self):
        default_lbl = "بداية" if self.node_type == "start" else "نهاية"
        lbl = QLabel("النص المكتوب داخل الشكل:")
        lbl.setStyleSheet("font-weight: 800;")
        self.simple_edit = QLineEdit(self.data.get("label", default_lbl))
        self.body_layout.addWidget(lbl)
        self.body_layout.addWidget(self.simple_edit)

    # 2. الإدخال
    def _build_input_editor(self):
        if not self.data.get("vars"):
            self.data["vars"] = [{"name": "أ", "mode": "fixed", "value": 2}]

        desc = QLabel(
            "حدد المتغيرات التي سيتم إدخالها في هذه الخطوة (يمكنك تحديد رقم ثابت أو جعل البرنامج يسأل الطالب عند التشغيل):"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #475569; font-size: 9.5pt;")
        self.body_layout.addWidget(desc)

        self.vars_container = QVBoxLayout()
        self.vars_container.setSpacing(8)
        wrap = QWidget()
        wrap.setLayout(self.vars_container)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(wrap)
        scroll.setMinimumHeight(150)
        scroll.setMaximumHeight(260)
        self.body_layout.addWidget(scroll)

        add_btn = QPushButton("➕ إضافة متغير آخر (مثل ب = 3)")
        add_btn.setProperty("class", "btnSecondary")
        add_btn.clicked.connect(self._add_input_var_row)
        self.body_layout.addWidget(add_btn, alignment=Qt.AlignRight)

        self._rebuild_input_rows()

    def _add_input_var_row(self):
        used = [v.get("name") for v in self.data["vars"]]
        next_var = next((c for c in COMMON_VARS if c not in used), "س")
        self.data["vars"].append({"name": next_var, "mode": "fixed", "value": 3})
        self._rebuild_input_rows()

    def _rebuild_input_rows(self):
        while self.vars_container.count():
            item = self.vars_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for idx, v in enumerate(self.data["vars"]):
            row_frame = QFrame()
            row_frame.setProperty("class", "settingsBox")
            row = QHBoxLayout(row_frame)
            row.setContentsMargins(8, 6, 8, 6)
            row.setSpacing(8)

            var_cb = QComboBox()
            options = list(dict.fromkeys(COMMON_VARS + [v.get("name", "أ")]))
            for opt in options:
                var_cb.addItem(f"المتغير ({opt})", opt)
            var_cb.setCurrentIndex(options.index(v.get("name", "أ")))
            var_cb.currentIndexChanged.connect(lambda _i, cb=var_cb, vd=v: vd.__setitem__("name", cb.currentData()))

            mode_cb = QComboBox()
            mode_cb.addItem("قيمة محددة داخل الشكل", "fixed")
            mode_cb.addItem("سؤال الطالب عند التشغيل", "prompt")
            mode_cb.setCurrentIndex(1 if v.get("mode") == "prompt" else 0)

            val_spin = QDoubleSpinBox()
            val_spin.setRange(-1_000_000, 1_000_000)
            val_spin.setDecimals(2)
            val_spin.setValue(float(v.get("value", 0)))
            val_spin.setEnabled(v.get("mode") != "prompt")
            val_spin.valueChanged.connect(
                lambda val, vd=v: vd.__setitem__("value", int(val) if val.is_integer() else val)
            )

            mode_cb.currentIndexChanged.connect(
                lambda _i, mcb=mode_cb, sp=val_spin, vd=v: (
                    vd.__setitem__("mode", mcb.currentData()),
                    sp.setEnabled(mcb.currentData() != "prompt"),
                )
            )

            del_btn = QPushButton("🗑️")
            del_btn.setProperty("class", "btnSecondary")
            del_btn.setFixedWidth(40)
            del_btn.setEnabled(len(self.data["vars"]) > 1)
            del_btn.clicked.connect(lambda _c, i=idx: (self.data["vars"].pop(i), self._rebuild_input_rows()))

            row.addWidget(var_cb, 2)
            row.addWidget(mode_cb, 3)
            row.addWidget(val_spin, 2)
            row.addWidget(del_btn)
            self.vars_container.addWidget(row_frame)

    # 3. العملية الحسابية
    def _build_process_editor(self):
        self.data.setdefault("targetVar", "ج")
        self.data.setdefault("leftOperand", "أ")
        self.data.setdefault("operator", "+")
        self.data.setdefault("rightOperand", "ب")

        # شريط المعاينة الأخضر
        prev_box = QFrame()
        prev_box.setObjectName("equationPreviewBox")
        prev_lay = QVBoxLayout(prev_box)
        self.proc_preview_lbl = QLabel()
        self.proc_preview_lbl.setAlignment(Qt.AlignCenter)
        self.proc_preview_lbl.setStyleSheet("font-size: 16pt; font-weight: 900; color: #14532d;")
        prev_lay.addWidget(self.proc_preview_lbl)
        self.body_layout.addWidget(prev_box)

        # 1. المتغير الهدف
        self.body_layout.addWidget(self._make_bold_label("1️⃣ اختر المتغير الذي سنحفظ فيه النتيجة (قبل علامة =):"))
        target_row = QHBoxLayout()
        self._target_btns = []
        for v in COMMON_VARS:
            b = self._make_pill(v, self.data["targetVar"] == v)
            b.clicked.connect(lambda _c, val=v, btn=b: self._pick_proc_target(val, btn))
            self._target_btns.append(b)
            target_row.addWidget(b)
        target_row.addStretch()
        self.body_layout.addLayout(target_row)

        # 2. الطرف الأول
        self.body_layout.addWidget(self._make_bold_label("2️⃣ الطرف الأول من العملية (اختر متغيراً أو اكتب رقماً):"))
        left_row = QHBoxLayout()
        self._left_btns = []
        for item in ["أ", "ب", "ج", "س", "ص", "1", "2", "10"]:
            b = self._make_pill(item, str(self.data["leftOperand"]) == item)
            b.clicked.connect(lambda _c, val=item, btn=b: self._pick_proc_left(val, btn))
            self._left_btns.append(b)
            left_row.addWidget(b)
        self.left_input = QLineEdit(str(self.data["leftOperand"]))
        self.left_input.setFixedWidth(85)
        self.left_input.setAlignment(Qt.AlignCenter)
        self.left_input.textChanged.connect(self._on_left_text)
        left_row.addWidget(self.left_input)
        self.body_layout.addLayout(left_row)

        # 3. العملية
        self.body_layout.addWidget(self._make_bold_label("3️⃣ اختر العملية الحسابية:"))
        op_grid = QGridLayout()
        self._op_btns = []
        for idx, (code, label, _sym) in enumerate(OPERATORS):
            b = self._make_pill(label, self.data["operator"] == code)
            b.clicked.connect(lambda _c, c=code, btn=b: self._pick_proc_op(c, btn))
            self._op_btns.append(b)
            op_grid.addWidget(b, idx // 3, idx % 3)
        self.body_layout.addLayout(op_grid)

        # 4. الطرف الثاني
        self.right_section = QWidget()
        rs_lay = QVBoxLayout(self.right_section)
        rs_lay.setContentsMargins(0, 0, 0, 0)
        rs_lay.addWidget(self._make_bold_label("4️⃣ الطرف الثاني من العملية (اختر متغيراً أو اكتب رقماً):"))
        right_row = QHBoxLayout()
        self._right_btns = []
        for item in ["أ", "ب", "ج", "س", "ص", "1", "2", "3", "10"]:
            b = self._make_pill(item, str(self.data["rightOperand"]) == item)
            b.clicked.connect(lambda _c, val=item, btn=b: self._pick_proc_right(val, btn))
            self._right_btns.append(b)
            right_row.addWidget(b)
        self.right_input = QLineEdit(str(self.data["rightOperand"]))
        self.right_input.setFixedWidth(85)
        self.right_input.setAlignment(Qt.AlignCenter)
        self.right_input.textChanged.connect(self._on_right_text)
        right_row.addWidget(self.right_input)
        rs_lay.addLayout(right_row)
        self.body_layout.addWidget(self.right_section)

        self._update_proc_preview()

    def _pick_proc_target(self, val, btn):
        self.data["targetVar"] = val
        for b in self._target_btns:
            b.setChecked(b is btn)
        self._update_proc_preview()

    def _pick_proc_left(self, val, btn):
        self.data["leftOperand"] = val
        self.left_input.setText(val)
        for b in self._left_btns:
            b.setChecked(b is btn)
        self._update_proc_preview()

    def _on_left_text(self, txt):
        self.data["leftOperand"] = txt.strip() or "0"
        self._update_proc_preview()

    def _pick_proc_op(self, code, btn):
        self.data["operator"] = code
        for b in self._op_btns:
            b.setChecked(b is btn)
        self._update_proc_preview()

    def _pick_proc_right(self, val, btn):
        self.data["rightOperand"] = val
        self.right_input.setText(val)
        for b in self._right_btns:
            b.setChecked(b is btn)
        self._update_proc_preview()

    def _on_right_text(self, txt):
        self.data["rightOperand"] = txt.strip() or "0"
        self._update_proc_preview()

    def _update_proc_preview(self):
        if self.data["operator"] == "assign":
            self.proc_preview_lbl.setText(f"{self.data['targetVar']} = {self.data['leftOperand']}")
            self.right_section.setVisible(False)
        else:
            sym = get_operator_symbol(self.data["operator"])
            self.proc_preview_lbl.setText(
                f"{self.data['targetVar']} = {self.data['leftOperand']} {sym} {self.data['rightOperand']}"
            )
            self.right_section.setVisible(True)

    # 4. القرار / الشرط
    def _build_decision_editor(self):
        self.data.setdefault("leftOperand", "ج")
        self.data.setdefault("comparator", ">")
        self.data.setdefault("rightOperand", "10")

        prev_box = QFrame()
        prev_box.setObjectName("equationPreviewBox")
        prev_lay = QVBoxLayout(prev_box)
        self.dec_math_lbl = QLabel()
        self.dec_math_lbl.setAlignment(Qt.AlignCenter)
        self.dec_math_lbl.setLayoutDirection(Qt.LeftToRight)
        self.dec_math_lbl.setStyleSheet("font-size: 17pt; font-weight: 900; color: #14532d;")
        self.dec_mean_lbl = QLabel()
        self.dec_mean_lbl.setAlignment(Qt.AlignCenter)
        self.dec_mean_lbl.setStyleSheet("font-size: 10.5pt; font-weight: 700; color: #15803d;")
        prev_lay.addWidget(self.dec_math_lbl)
        prev_lay.addWidget(self.dec_mean_lbl)
        self.body_layout.addWidget(prev_box)

        self.body_layout.addWidget(self._make_bold_label("1️⃣ الطرف الأول (المتغير الذي نتحقق منه):"))
        lrow = QHBoxLayout()
        self._dec_left_btns = []
        for v in COMMON_VARS:
            b = self._make_pill(v, str(self.data["leftOperand"]) == v)
            b.clicked.connect(lambda _c, val=v, btn=b: self._pick_dec_left(val, btn))
            self._dec_left_btns.append(b)
            lrow.addWidget(b)
        self.dec_left_input = QLineEdit(str(self.data["leftOperand"]))
        self.dec_left_input.setFixedWidth(85)
        self.dec_left_input.setAlignment(Qt.AlignCenter)
        self.dec_left_input.textChanged.connect(lambda t: (self.data.__setitem__("leftOperand", t.strip() or "أ"), self._update_dec_preview()))
        lrow.addWidget(self.dec_left_input)
        self.body_layout.addLayout(lrow)

        self.body_layout.addWidget(self._make_bold_label("2️⃣ اختر نوع المقارنة (الشرط):"))
        cgrid = QGridLayout()
        self._dec_cmp_btns = []
        for idx, (code, label, sym) in enumerate(COMPARATORS):
            b = self._make_pill(f"{label} ({sym})", self.data["comparator"] == code)
            b.clicked.connect(lambda _c, c=code, btn=b: self._pick_dec_cmp(c, btn))
            self._dec_cmp_btns.append(b)
            cgrid.addWidget(b, idx // 3, idx % 3)
        self.body_layout.addLayout(cgrid)

        self.body_layout.addWidget(self._make_bold_label("3️⃣ الطرف الثاني للمقارنة (متغير أو رقم):"))
        rrow = QHBoxLayout()
        self._dec_right_btns = []
        for item in ["أ", "ب", "ج", "0", "5", "10", "20", "50"]:
            b = self._make_pill(item, str(self.data["rightOperand"]) == item)
            b.clicked.connect(lambda _c, val=item, btn=b: self._pick_dec_right(val, btn))
            self._dec_right_btns.append(b)
            rrow.addWidget(b)
        self.dec_right_input = QLineEdit(str(self.data["rightOperand"]))
        self.dec_right_input.setFixedWidth(85)
        self.dec_right_input.setAlignment(Qt.AlignCenter)
        self.dec_right_input.textChanged.connect(lambda t: (self.data.__setitem__("rightOperand", t.strip() or "0"), self._update_dec_preview()))
        rrow.addWidget(self.dec_right_input)
        self.body_layout.addLayout(rrow)

        self._update_dec_preview()

    def _pick_dec_left(self, val, btn):
        self.data["leftOperand"] = val
        self.dec_left_input.setText(val)
        for b in self._dec_left_btns:
            b.setChecked(b is btn)
        self._update_dec_preview()

    def _pick_dec_cmp(self, code, btn):
        self.data["comparator"] = code
        for b in self._dec_cmp_btns:
            b.setChecked(b is btn)
        self._update_dec_preview()

    def _pick_dec_right(self, val, btn):
        self.data["rightOperand"] = val
        self.dec_right_input.setText(val)
        for b in self._dec_right_btns:
            b.setChecked(b is btn)
        self._update_dec_preview()

    def _update_dec_preview(self):
        _, label, _ = get_comparator_info(self.data["comparator"])
        glyph = get_decision_visual_glyph(self.data["comparator"])
        self.dec_math_lbl.setText(f"{self.data['rightOperand']}  {glyph}  {self.data['leftOperand']}")
        self.dec_mean_lbl.setText(f"المعنى: هل ({self.data['leftOperand']}) {label} ({self.data['rightOperand']}) ؟")

    # 5. الطباعة / الإخراج
    def _build_output_editor(self):
        self.data.setdefault("outputType", "var")
        self.data.setdefault("varName", "ج")
        self.data.setdefault("customText", "ناجح")

        self.body_layout.addWidget(self._make_bold_label("ماذا تريد أن يطبع البرنامج؟"))
        trow = QHBoxLayout()
        self.btn_out_var = self._make_pill("📦 طباعة قيمة متغير (مثل: اطبع ج)", self.data["outputType"] == "var")
        self.btn_out_text = self._make_pill("💬 طباعة عبارة نصية", self.data["outputType"] == "text")
        self.btn_out_var.clicked.connect(lambda: self._switch_output_type("var"))
        self.btn_out_text.clicked.connect(lambda: self._switch_output_type("text"))
        trow.addWidget(self.btn_out_var)
        trow.addWidget(self.btn_out_text)
        self.body_layout.addLayout(trow)

        self.out_var_box = QWidget()
        vlay = QVBoxLayout(self.out_var_box)
        vlay.setContentsMargins(0, 0, 0, 0)
        vlay.addWidget(self._make_bold_label("اختر المتغير المراد طباعة نتيجته:"))
        prow = QHBoxLayout()
        self._out_var_btns = []
        for v in COMMON_VARS:
            b = self._make_pill(v, self.data["varName"] == v)
            b.clicked.connect(lambda _c, val=v, btn=b: self._pick_out_var(val, btn))
            self._out_var_btns.append(b)
            prow.addWidget(b)
        prow.addStretch()
        vlay.addLayout(prow)
        self.body_layout.addWidget(self.out_var_box)

        self.out_text_box = QWidget()
        tlay = QVBoxLayout(self.out_text_box)
        tlay.setContentsMargins(0, 0, 0, 0)
        tlay.addWidget(self._make_bold_label("اكتب العبارة التي ستظهر على شاشة المخرجات:"))
        self.out_text_edit = QLineEdit(self.data.get("customText", "ناجح"))
        self.out_text_edit.setPlaceholderText("مثال: ناجح")
        tlay.addWidget(self.out_text_edit)
        self.body_layout.addWidget(self.out_text_box)

        self._switch_output_type(self.data["outputType"])

    def _switch_output_type(self, out_type: str):
        self.data["outputType"] = out_type
        self.btn_out_var.setChecked(out_type == "var")
        self.btn_out_text.setChecked(out_type == "text")
        self.out_var_box.setVisible(out_type == "var")
        self.out_text_box.setVisible(out_type == "text")

    def _pick_out_var(self, val, btn):
        self.data["varName"] = val
        for b in self._out_var_btns:
            b.setChecked(b is btn)

    def _make_bold_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("font-size: 9.8pt; font-weight: 800;")
        return lbl

    def _make_pill(self, text: str, checked: bool) -> QPushButton:
        b = QPushButton(text)
        b.setCheckable(True)
        b.setChecked(checked)
        b.setProperty("class", "pillBtn")
        return b
