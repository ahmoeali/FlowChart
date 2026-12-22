"""نافذة الإعدادات (إعدادات المظهر للطالب + لوحة المعلم المحمية بكلمة سر)."""

import copy

from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QColor, QDesktopServices
from PyQt5.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..constants import DEFAULT_COLORS, DEFAULT_SETTINGS, GITHUB_REPO_URL


class ColorButton(QPushButton):
    def __init__(self, hex_color: str, parent=None):
        super().__init__(parent)
        self.setFixedSize(46, 30)
        self.setCursor(Qt.PointingHandCursor)
        self._color = hex_color
        self._update_style()
        self.clicked.connect(self._pick)

    def _update_style(self):
        self.setStyleSheet(
            f"background-color: {self._color}; border: 2px solid #94a3b8; border-radius: 6px;"
        )

    def _pick(self):
        col = QColorDialog.getColor(QColor(self._color), self, "اختر اللون")
        if col.isValid():
            self._color = col.name()
            self._update_style()

    def color_hex(self) -> str:
        return self._color

    def set_color_hex(self, hex_color: str):
        self._color = hex_color
        self._update_style()


class SettingsDialog(QDialog):
    def __init__(self, settings_manager, examples_manager, canvas_view, notify_fn, parent=None):
        super().__init__(parent)
        self.settings_manager = settings_manager
        self.examples_manager = examples_manager
        self.canvas_view = canvas_view
        self.notify_fn = notify_fn
        self.setWindowTitle("⚙️ إعدادات البرنامج")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(620)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs)

        self._build_student_tab()
        self._build_teacher_tab()
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # التذييل مع رابط GitHub الثابت (غير قابل للتغيير من أي مستخدم)
        footer = QHBoxLayout()
        gh_label = QLabel(
            f'🌟 مشروع تعليمي مفتوح المصدر — '
            f'<a href="{GITHUB_REPO_URL}" style="color:#2563eb; font-weight:800; text-decoration:none;">GitHub</a>'
        )
        gh_label.setOpenExternalLinks(False)
        gh_label.linkActivated.connect(lambda _url: QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL)))
        gh_label.setToolTip(GITHUB_REPO_URL)
        gh_label.setStyleSheet("font-size: 9.5pt; font-weight: 600;")
        footer.addWidget(gh_label)
        footer.addStretch()

        btn_save = QPushButton("حفظ وإغلاق ✅")
        btn_save.setProperty("class", "btnPrimary")
        btn_save.clicked.connect(self._save_and_close)
        footer.addWidget(btn_save)
        root.addLayout(footer)

        self._populate_values()

    def _build_student_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        self.lock_notice = QLabel("🔒 قام المعلم بتثبيت الألوان والخطوط الافتراضية للمعمل.")
        self.lock_notice.setStyleSheet(
            "background-color: #fef3c7; color: #92400e; padding: 8px 12px; border-radius: 8px; font-weight: 800;"
        )
        self.lock_notice.setVisible(False)
        lay.addWidget(self.lock_notice)

        top_grid = QGridLayout()
        top_grid.addWidget(self._bold_lbl("سمة العرض (Theme):"), 0, 0)
        self.cb_theme = QComboBox()
        self.cb_theme.addItem("☀️ نهاري مريح (افتراضي)", "light")
        self.cb_theme.addItem("🌙 ليلي داكن (Dark Mode)", "dark")
        self.cb_theme.addItem("📽️ وضع السبورة الذكية / البروجكتور (تباين عالٍ)", "projector")
        top_grid.addWidget(self.cb_theme, 1, 0)

        top_grid.addWidget(self._bold_lbl("شبكة خلفية الرسم:"), 0, 1)
        self.cb_grid = QComboBox()
        self.cb_grid.addItem("إظهار الشبكة + محاذاة تلقائية", "both")
        self.cb_grid.addItem("إظهار الشبكة فقط", "show")
        self.cb_grid.addItem("إخفاء الشبكة", "none")
        top_grid.addWidget(self.cb_grid, 1, 1)
        lay.addLayout(top_grid)

        self.custom_group = QWidget()
        cg_lay = QVBoxLayout(self.custom_group)
        cg_lay.setContentsMargins(0, 0, 0, 0)
        cg_lay.setSpacing(12)

        font_grid = QGridLayout()
        font_grid.addWidget(self._bold_lbl("نوع الخط داخل الأشكال:"), 0, 0)
        self.cb_font = QComboBox()
        self.cb_font.addItem("خط حديث دائري (Segoe UI)", "Segoe UI")
        self.cb_font.addItem("خط كلاسيكي واضح (Tahoma)", "Tahoma")
        self.cb_font.addItem("خط برمجي عريض (Courier New)", "Courier New")
        font_grid.addWidget(self.cb_font, 1, 0)

        font_grid.addWidget(self._bold_lbl("حجم الخط ولون النص داخل الأشكال:"), 0, 1)
        fs_row = QHBoxLayout()
        self.cb_font_size = QComboBox()
        self.cb_font_size.addItem("صغير (11)", 11)
        self.cb_font_size.addItem("متوسط (13 - افتراضي)", 13)
        self.cb_font_size.addItem("كبير (15 - للسبورة)", 15)
        self.cb_font_size.addItem("كبير جداً (18)", 18)
        self.btn_text_color = ColorButton("#0f172a")
        self.btn_text_color.setToolTip("لون النص داخل الأشكال")
        fs_row.addWidget(self.cb_font_size, 1)
        fs_row.addWidget(self.btn_text_color)
        font_grid.addLayout(fs_row, 1, 1)
        cg_lay.addLayout(font_grid)

        col_header = QHBoxLayout()
        col_header.addWidget(self._bold_lbl("الألوان الافتراضية للأشكال الهندسية:"))
        col_header.addStretch()
        btn_reset_cols = QPushButton("🔄 استعادة الألوان الأصلية")
        btn_reset_cols.setProperty("class", "btnSecondary")
        btn_reset_cols.clicked.connect(self._reset_default_colors)
        col_header.addWidget(btn_reset_cols)
        cg_lay.addLayout(col_header)

        cols_grid = QGridLayout()
        cols_grid.setSpacing(8)
        self.color_btns = {}
        color_items = [
            ("start", "🟢 شكل البداية"),
            ("end", "🔴 شكل النهاية"),
            ("input", "🔵 شكل الإدخال"),
            ("process", "🟣 العملية الحسابية"),
            ("decision", "🟠 القرار / الشرط"),
            ("output", "🩵 شكل الطباعة"),
        ]
        for idx, (key, title) in enumerate(color_items):
            box = QFrame()
            box.setProperty("class", "settingsBox")
            bl = QHBoxLayout(box)
            bl.setContentsMargins(10, 6, 10, 6)
            lbl = QLabel(title)
            lbl.setStyleSheet("font-weight: 700;")
            cb = ColorButton(DEFAULT_COLORS[key])
            self.color_btns[key] = cb
            bl.addWidget(lbl)
            bl.addStretch()
            bl.addWidget(cb)
            cols_grid.addWidget(box, idx // 2, idx % 2)
        cg_lay.addLayout(cols_grid)

        lay.addWidget(self.custom_group)
        lay.addStretch()
        self.tabs.addTab(tab, "🎨 المظهر والألوان والخطوط")

    def _build_teacher_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(12)

        # شاشة القفل
        self.lock_box = QFrame()
        self.lock_box.setObjectName("teacherLockBox")
        lb_lay = QVBoxLayout(self.lock_box)
        lb_lay.setContentsMargins(24, 28, 24, 28)
        lb_lay.setSpacing(10)
        lb_lay.setAlignment(Qt.AlignCenter)

        icon = QLabel("🔐")
        icon.setStyleSheet("font-size: 28pt;")
        icon.setAlignment(Qt.AlignCenter)
        title = QLabel("منطقة خاصة بالمعلم")
        title.setStyleSheet("font-size: 13pt; font-weight: 800;")
        title.setAlignment(Qt.AlignCenter)
        desc = QLabel("أدخل كلمة سر المعلم لتعديل بيانات المدرسة أو قفل الإعدادات للطلاب:")
        desc.setAlignment(Qt.AlignCenter)

        pwd_row = QHBoxLayout()
        pwd_row.addStretch()
        self.pwd_input = QLineEdit()
        self.pwd_input.setEchoMode(QLineEdit.Password)
        self.pwd_input.setPlaceholderText("كلمة السر...")
        self.pwd_input.setAlignment(Qt.AlignCenter)
        self.pwd_input.setFixedWidth(220)
        self.pwd_input.returnPressed.connect(self._attempt_unlock)
        btn_unlock = QPushButton("دخول")
        btn_unlock.setProperty("class", "btnPrimary")
        btn_unlock.clicked.connect(self._attempt_unlock)
        pwd_row.addWidget(self.pwd_input)
        pwd_row.addWidget(btn_unlock)
        pwd_row.addStretch()

        self.pwd_err = QLabel("❌ كلمة السر غير صحيحة")
        self.pwd_err.setStyleSheet("color: #ef4444; font-weight: 800;")
        self.pwd_err.setAlignment(Qt.AlignCenter)
        self.pwd_err.setVisible(False)

        lb_lay.addWidget(icon)
        lb_lay.addWidget(title)
        lb_lay.addWidget(desc)
        lb_lay.addLayout(pwd_row)
        lb_lay.addWidget(self.pwd_err)
        lay.addWidget(self.lock_box)

        # محتوى المعلم بعد فتح القفل (بدون أي حقل لتعديل رابط GitHub)
        self.unlocked_box = QWidget()
        ul = QVBoxLayout(self.unlocked_box)
        ul.setContentsMargins(0, 0, 0, 0)
        ul.setSpacing(12)

        ul.addWidget(self._bold_lbl("🏫 اسم المدرسة / المعمل (يظهر في الأعلى وفي الصور):"))
        self.edit_school_name = QLineEdit()
        self.edit_school_name.setPlaceholderText("مثال: مدرسة النور الإعدادية - مختبر الحاسوب")
        ul.addWidget(self.edit_school_name)

        g2 = QGridLayout()
        g2.addWidget(self._bold_lbl("🔢 شكل الأرقام في المخطط والنتائج:"), 0, 0)
        self.cb_numerals = QComboBox()
        self.cb_numerals.addItem("الأرقام العربية الغربية (1, 2, 3)", "western")
        self.cb_numerals.addItem("الأرقام العربية الشرقية (١، ٢، ٣)", "eastern")
        g2.addWidget(self.cb_numerals, 1, 0)

        g2.addWidget(self._bold_lbl("🔁 الحد الأقصى للخطوات (الحماية من الحلقات اللانهائية):"), 0, 1)
        self.spin_max_loop = QSpinBox()
        self.spin_max_loop.setRange(10, 500)
        self.spin_max_loop.setValue(60)
        g2.addWidget(self.spin_max_loop, 1, 1)
        ul.addLayout(g2)

        chk_row = QHBoxLayout()
        self.chk_lock_colors = QCheckBox("🔒 منع الطلاب من تغيير الألوان والخطوط")
        self.chk_lock_colors.setStyleSheet("font-weight: 700;")
        self.chk_mute_audio = QCheckBox("🔇 كتم الأصوات في المعمل")
        self.chk_mute_audio.setStyleSheet("font-weight: 700;")
        chk_row.addWidget(self.chk_lock_colors)
        chk_row.addStretch()
        chk_row.addWidget(self.chk_mute_audio)
        ul.addLayout(chk_row)

        # إضافة تمرين مخصص
        ex_frame = QFrame()
        ex_frame.setProperty("class", "settingsBox")
        ex_lay = QVBoxLayout(ex_frame)
        ex_lay.addWidget(self._bold_lbl('📚 إضافة المخطط الحالي إلى "أمثلة وتمارين المنهج":'))
        ex_row = QHBoxLayout()
        self.edit_custom_ex = QLineEdit()
        self.edit_custom_ex.setPlaceholderText("اسم التمرين الجديد (مثال: واجب الحصة 3 - حساب المتوسط)")
        btn_add_ex = QPushButton("➕ إضافة للأمثلة")
        btn_add_ex.setProperty("class", "btnPrimary")
        btn_add_ex.clicked.connect(self._add_custom_example)
        ex_row.addWidget(self.edit_custom_ex, 1)
        ex_row.addWidget(btn_add_ex)
        ex_lay.addLayout(ex_row)
        ul.addWidget(ex_frame)

        # تغيير كلمة سر المعلم
        pw_frame = QFrame()
        pw_frame.setProperty("class", "settingsBox")
        pw_lay = QVBoxLayout(pw_frame)
        pw_lay.addWidget(self._bold_lbl("🔑 تغيير كلمة سر المعلم (الافتراضية FlowChart):"))
        pw_row = QHBoxLayout()
        self.edit_new_pwd = QLineEdit()
        self.edit_new_pwd.setEchoMode(QLineEdit.Password)
        self.edit_new_pwd.setPlaceholderText("اكتب كلمة السر الجديدة...")
        btn_chg_pwd = QPushButton("تحديث كلمة السر")
        btn_chg_pwd.setProperty("class", "btnSecondary")
        btn_chg_pwd.clicked.connect(self._change_password)
        pw_row.addWidget(self.edit_new_pwd, 1)
        pw_row.addWidget(btn_chg_pwd)
        pw_lay.addLayout(pw_row)
        ul.addWidget(pw_frame)

        ul.addStretch()
        lay.addWidget(self.unlocked_box)
        self.unlocked_box.setVisible(False)
        self.tabs.addTab(tab, "🔒 إعدادات المعلم (محمي)")

    def _populate_values(self):
        s = self.settings_manager.settings
        self.cb_theme.setCurrentIndex(max(0, self.cb_theme.findData(s.get("theme", "light"))))
        self.cb_grid.setCurrentIndex(max(0, self.cb_grid.findData(s.get("gridMode", "both"))))
        self.cb_font.setCurrentIndex(max(0, self.cb_font.findData(s.get("fontFamily", "Segoe UI"))))
        self.cb_font_size.setCurrentIndex(max(0, self.cb_font_size.findData(int(s.get("fontSize", 13)))))
        self.btn_text_color.set_color_hex(s.get("shapeTextColor", "#0f172a"))

        for key, btn in self.color_btns.items():
            btn.set_color_hex(s.get("colors", {}).get(key, DEFAULT_COLORS[key]))

        locked = bool(s.get("lockStudentColors")) and not self.settings_manager.teacher_unlocked_session
        self.custom_group.setEnabled(not locked)
        self.lock_notice.setVisible(locked)

        self.edit_school_name.setText(s.get("schoolName", DEFAULT_SETTINGS["schoolName"]))
        self.cb_numerals.setCurrentIndex(max(0, self.cb_numerals.findData(s.get("numeralFormat", "western"))))
        self.spin_max_loop.setValue(int(s.get("maxLoopSteps", 60)))
        self.chk_lock_colors.setChecked(bool(s.get("lockStudentColors")))
        self.chk_mute_audio.setChecked(bool(s.get("muteAudio")))

    def _on_tab_changed(self, idx: int):
        if idx == 1:
            self.pwd_err.setVisible(False)
            self.pwd_input.clear()
            unlocked = self.settings_manager.teacher_unlocked_session
            self.lock_box.setVisible(not unlocked)
            self.unlocked_box.setVisible(unlocked)
            if not unlocked:
                self.pwd_input.setFocus()
        else:
            self._populate_values()

    def _attempt_unlock(self):
        entered = self.pwd_input.text()
        if entered == self.settings_manager.settings.get("teacherPassword", "FlowChart"):
            self.settings_manager.teacher_unlocked_session = True
            self.lock_box.setVisible(False)
            self.unlocked_box.setVisible(True)
            self.pwd_err.setVisible(False)
            self._populate_values()
            self.notify_fn("مرحباً أستاذ! تم فتح إعدادات المعلم بنجاح 🔓", "success")
        else:
            self.pwd_err.setVisible(True)
            self.settings_manager.play_sound("error")

    def unlock_teacher_programmatically(self, password: str) -> bool:
        self.tabs.setCurrentIndex(1)
        self.pwd_input.setText(password)
        self._attempt_unlock()
        return self.settings_manager.teacher_unlocked_session

    def _change_password(self):
        new_pwd = self.edit_new_pwd.text().strip()
        if not new_pwd:
            self.notify_fn("يرجى كتابة كلمة السر الجديدة أولاً", "error")
            return
        self.settings_manager.update_settings({"teacherPassword": new_pwd})
        self.edit_new_pwd.clear()
        self.notify_fn("تم تحديث كلمة سر المعلم بنجاح! 🔑", "success")

    def _add_custom_example(self):
        title = self.edit_custom_ex.text().strip()
        if not title:
            self.notify_fn("يرجى كتابة اسم للتمرين الجديد أولاً", "error")
            return
        self.examples_manager.add_teacher_example(title, self.canvas_view.export_graph_data())
        self.edit_custom_ex.clear()
        self.notify_fn(f'تمت إضافة "{title}" إلى قائمة الأمثلة الجاهزة للطلاب! 📚', "success")

    def _reset_default_colors(self):
        for key, btn in self.color_btns.items():
            btn.set_color_hex(DEFAULT_COLORS[key])
        self.btn_text_color.set_color_hex(DEFAULT_SETTINGS["shapeTextColor"])
        self.cb_font_size.setCurrentIndex(max(0, self.cb_font_size.findData(DEFAULT_SETTINGS["fontSize"])))
        self.notify_fn("تمت استعادة الألوان الأصلية للأشكال 🎨", "info")

    def _save_and_close(self):
        s = self.settings_manager.settings
        updates = {
            "theme": self.cb_theme.currentData(),
            "gridMode": self.cb_grid.currentData(),
        }

        if not s.get("lockStudentColors") or self.settings_manager.teacher_unlocked_session:
            colors = copy.deepcopy(s.get("colors", DEFAULT_COLORS))
            for key, btn in self.color_btns.items():
                colors[key] = btn.color_hex()
            updates.update(
                {
                    "fontFamily": self.cb_font.currentData(),
                    "fontSize": int(self.cb_font_size.currentData()),
                    "shapeTextColor": self.btn_text_color.color_hex(),
                    "colors": colors,
                }
            )

        if self.settings_manager.teacher_unlocked_session:
            updates.update(
                {
                    "schoolName": self.edit_school_name.text().strip() or DEFAULT_SETTINGS["schoolName"],
                    "numeralFormat": self.cb_numerals.currentData(),
                    "maxLoopSteps": int(self.spin_max_loop.value()),
                    "lockStudentColors": self.chk_lock_colors.isChecked(),
                    "muteAudio": self.chk_mute_audio.isChecked(),
                }
            )

        self.settings_manager.update_settings(updates)
        self.notify_fn("تم حفظ الإعدادات وتطبيقها بنجاح ✅", "success")
        self.accept()

    def _bold_lbl(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("font-size: 9.5pt; font-weight: 800;")
        return lbl
