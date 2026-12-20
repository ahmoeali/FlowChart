"""أنماط الواجهة الحديثة (QSS) لثلاث سمات: نهاري، ليلي، ووضع السبورة الذكية."""


def get_theme_palette(theme: str) -> dict:
    if theme == "dark":
        return {
            "bg_app": "#0f172a",
            "bg_panel": "#1e293b",
            "bg_panel_header": "#273549",
            "bg_canvas": "#0f172a",
            "grid_color": "#334155",
            "text_primary": "#f8fafc",
            "text_secondary": "#cbd5e1",
            "text_muted": "#94a3b8",
            "border_color": "#334155",
            "topbar_start": "#0f172a",
            "topbar_end": "#1e3a8a",
            "arrow_default": "#94a3b8",
            "card_accent_bg": "rgba(37, 99, 235, 0.16)",
        }
    if theme == "projector":
        return {
            "bg_app": "#ffffff",
            "bg_panel": "#ffffff",
            "bg_panel_header": "#e2e8f0",
            "bg_canvas": "#ffffff",
            "grid_color": "#94a3b8",
            "text_primary": "#000000",
            "text_secondary": "#1e293b",
            "text_muted": "#334155",
            "border_color": "#0f172a",
            "topbar_start": "#0f172a",
            "topbar_end": "#1d4ed8",
            "arrow_default": "#0f172a",
            "card_accent_bg": "#e2e8f0",
        }
    # light (default)
    return {
        "bg_app": "#f0f4f8",
        "bg_panel": "#ffffff",
        "bg_panel_header": "#f8fafc",
        "bg_canvas": "#f8fafc",
        "grid_color": "#cbd5e1",
        "text_primary": "#1e293b",
        "text_secondary": "#475569",
        "text_muted": "#64748b",
        "border_color": "#cbd5e1",
        "topbar_start": "#1e3a8a",
        "topbar_end": "#2563eb",
        "arrow_default": "#475569",
        "card_accent_bg": "#eff6ff",
    }


def build_stylesheet(settings: dict) -> str:
    theme = settings.get("theme", "light")
    p = get_theme_palette(theme)
    font_family = settings.get("fontFamily", "Segoe UI")
    border_w = "2px" if theme == "projector" else "1px"

    return f"""
    QMainWindow, QDialog {{
        background-color: {p['bg_app']};
        color: {p['text_primary']};
        font-family: "{font_family}", "Segoe UI", "Tahoma", sans-serif;
    }}

    QWidget {{
        color: {p['text_primary']};
        font-family: "{font_family}", "Segoe UI", "Tahoma", sans-serif;
    }}

    /* ===== الشريط العلوي ===== */
    QFrame#topBar {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p['topbar_start']}, stop:1 {p['topbar_end']});
        border: none;
    }}

    QLabel#appTitle {{
        color: #ffffff;
        font-size: 16pt;
        font-weight: 800;
    }}

    QLabel#schoolSubtitle {{
        color: rgba(255, 255, 255, 0.88);
        font-size: 9pt;
        font-weight: 600;
    }}

    QLabel#appLogo {{
        background-color: rgba(255, 255, 255, 0.18);
        border: 2px solid rgba(255, 255, 255, 0.35);
        border-radius: 11px;
        font-size: 18pt;
        padding: 2px;
    }}

    QPushButton#studentBadgeBtn {{
        background-color: rgba(255, 255, 255, 0.16);
        color: #ffffff;
        border: 1px solid rgba(255, 255, 255, 0.35);
        border-radius: 16px;
        padding: 6px 14px;
        font-size: 9.5pt;
        font-weight: 700;
    }}
    QPushButton#studentBadgeBtn:hover {{
        background-color: rgba(255, 255, 255, 0.28);
    }}

    QFrame#toolbarGroup {{
        background-color: rgba(15, 23, 42, 0.24);
        border: 1px solid rgba(255, 255, 255, 0.16);
        border-radius: 11px;
    }}

    QFrame#execGroup {{
        background-color: rgba(15, 23, 42, 0.36);
        border: 1px solid rgba(255, 255, 255, 0.26);
        border-radius: 11px;
    }}

    QPushButton.toolBtn {{
        background-color: rgba(255, 255, 255, 0.14);
        color: #ffffff;
        border: 1px solid rgba(255, 255, 255, 0.22);
        border-radius: 8px;
        padding: 6px 11px;
        font-size: 9.5pt;
        font-weight: 700;
    }}
    QPushButton.toolBtn:hover:enabled {{
        background-color: rgba(255, 255, 255, 0.28);
    }}
    QPushButton.toolBtn:disabled {{
        color: rgba(255, 255, 255, 0.45);
        background-color: rgba(255, 255, 255, 0.06);
    }}

    QPushButton#btnRun {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #10b981, stop:1 #059669);
        border: 1px solid #34d399;
        color: #ffffff;
        border-radius: 8px;
        padding: 6px 13px;
        font-size: 10pt;
        font-weight: 800;
    }}
    QPushButton#btnRun:hover {{
        background: #059669;
    }}

    QPushButton#btnStep {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f59e0b, stop:1 #d97706);
        border: 1px solid #fbbf24;
        color: #ffffff;
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 10pt;
        font-weight: 800;
    }}
    QPushButton#btnStep:hover {{
        background: #d97706;
    }}

    QPushButton#btnResetExec {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ef4444, stop:1 #dc2626);
        border: 1px solid #f87171;
        color: #ffffff;
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 10pt;
        font-weight: 800;
    }}
    QPushButton#btnResetExec:disabled {{
        background: rgba(239, 68, 68, 0.35);
        border-color: rgba(248, 113, 113, 0.35);
        color: rgba(255, 255, 255, 0.55);
    }}

    QPushButton#btnExamples {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #8b5cf6, stop:1 #6d28d9);
        border: 1px solid #a78bfa;
        color: #ffffff;
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 9.5pt;
        font-weight: 800;
    }}
    QPushButton#btnExamples:hover {{
        background: #6d28d9;
    }}

    QSlider#speedSlider::groove:horizontal {{
        height: 6px;
        background: rgba(255, 255, 255, 0.3);
        border-radius: 3px;
    }}
    QSlider#speedSlider::sub-page:horizontal {{
        background: #fbbf24;
        border-radius: 3px;
    }}
    QSlider#speedSlider::handle:horizontal {{
        background: #ffffff;
        border: 2px solid #f59e0b;
        width: 14px;
        margin: -5px 0;
        border-radius: 8px;
    }}

    /* ===== اللوحات الجانبية والوسطى ===== */
    QFrame.panel {{
        background-color: {p['bg_panel']};
        border: {border_w} solid {p['border_color']};
        border-radius: 14px;
    }}

    QFrame.panelHeader {{
        background-color: {p['bg_panel_header']};
        border-bottom: {border_w} solid {p['border_color']};
        border-top-left-radius: 13px;
        border-top-right-radius: 13px;
    }}

    QLabel.panelTitle {{
        font-size: 12pt;
        font-weight: 800;
        color: {p['text_primary']};
    }}

    QLabel.panelSub {{
        font-size: 8.5pt;
        font-weight: 600;
        color: {p['text_muted']};
    }}

    /* بطاقات الأشكال في القائمة اليمنى */
    QFrame.shapePaletteCard {{
        background-color: {p['bg_panel_header']};
        border: 1.5px solid {p['border_color']};
        border-radius: 11px;
    }}
    QFrame.shapePaletteCard:hover {{
        border: 2px solid #2563eb;
        background-color: {p['card_accent_bg']};
    }}

    QFrame#helperTipBox {{
        background-color: rgba(37, 99, 235, 0.08);
        border: 1.5px dashed #2563eb;
        border-radius: 11px;
    }}

    /* شريط الحالة والتكبير داخل اللوحة الوسطى */
    QFrame#statusPill {{
        background-color: {p['bg_panel']};
        border: 1.5px solid {p['border_color']};
        border-radius: 16px;
    }}
    QFrame#statusPill[mode="running"] {{
        background-color: #fef3c7;
        border: 1.5px solid #f59e0b;
    }}
    QFrame#statusPill[mode="completed"] {{
        background-color: #d1fae5;
        border: 1.5px solid #10b981;
    }}
    QFrame#statusPill[mode="error"] {{
        background-color: #fee2e2;
        border: 1.5px solid #ef4444;
    }}

    QLabel#statusText[mode="running"] {{
        color: #92400e;
    }}
    QLabel#statusText[mode="completed"] {{
        color: #065f46;
    }}
    QLabel#statusText[mode="error"] {{
        color: #991b1b;
    }}

    QFrame#zoomBox {{
        background-color: {p['bg_panel']};
        border: 1.5px solid {p['border_color']};
        border-radius: 10px;
    }}

    QPushButton.zoomBtn {{
        background: transparent;
        border: none;
        border-radius: 6px;
        font-size: 11pt;
        font-weight: 800;
        padding: 2px 6px;
        color: {p['text_primary']};
    }}
    QPushButton.zoomBtn:hover {{
        background-color: {p['bg_panel_header']};
    }}

    /* شريط الإجراءات السريع للشكل المحدد */
    QFrame#quickActionBar {{
        background-color: #1e293b;
        border-radius: 10px;
        border: 1px solid #334155;
    }}
    QPushButton.quickBtn {{
        background-color: rgba(255, 255, 255, 0.14);
        color: #ffffff;
        border: none;
        border-radius: 6px;
        padding: 4px 10px;
        font-size: 9pt;
        font-weight: 700;
    }}
    QPushButton.quickBtn:hover {{
        background-color: #2563eb;
    }}
    QPushButton.quickBtnDanger:hover {{
        background-color: #ef4444;
    }}

    /* بطاقات المراقبة في القائمة اليسرى */
    QFrame.monitorCard {{
        background-color: {p['bg_panel_header']};
        border: {border_w} solid {p['border_color']};
        border-radius: 11px;
    }}
    QFrame.monitorCardHeader {{
        background-color: {p['card_accent_bg']};
        border-bottom: 1px solid {p['border_color']};
        border-top-left-radius: 10px;
        border-top-right-radius: 10px;
    }}

    QListWidget.traceList {{
        background-color: {p['bg_panel']};
        border: none;
        border-bottom-left-radius: 10px;
        border-bottom-right-radius: 10px;
        outline: none;
        font-size: 10.5pt;
        font-weight: 700;
    }}
    QListWidget.traceList::item {{
        padding: 5px 8px;
        border-bottom: 1px dashed {p['border_color']};
    }}
    QListWidget.traceList::item:hover {{
        background-color: rgba(37, 99, 235, 0.08);
    }}

    QTextEdit#screenOutputBox {{
        background-color: #0f172a;
        color: #4ade80;
        border: none;
        border-bottom-left-radius: 10px;
        border-bottom-right-radius: 10px;
        font-family: "Consolas", "Courier New", monospace;
        font-size: 11.5pt;
        font-weight: 700;
        padding: 6px;
    }}

    /* التبويبات */
    QTabWidget::pane {{
        border: none;
        background-color: {p['bg_panel']};
    }}
    QTabBar::tab {{
        background-color: {p['bg_panel_header']};
        color: {p['text_muted']};
        padding: 8px 10px;
        font-size: 9.5pt;
        font-weight: 800;
        border-bottom: 3px solid transparent;
        margin-left: 2px;
    }}
    QTabBar::tab:selected {{
        color: #2563eb;
        background-color: {p['bg_panel']};
        border-bottom: 3px solid #2563eb;
    }}

    /* أزرار وحقول النوافذ المنبثقة */
    QLineEdit, QComboBox, QSpinBox {{
        background-color: {p['bg_panel']};
        color: {p['text_primary']};
        border: 1.5px solid {p['border_color']};
        border-radius: 8px;
        padding: 6px 10px;
        font-size: 10pt;
        font-weight: 700;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border-color: #2563eb;
    }}

    QPushButton.btnPrimary {{
        background-color: #2563eb;
        color: #ffffff;
        border: none;
        border-radius: 9px;
        padding: 8px 18px;
        font-size: 10pt;
        font-weight: 800;
    }}
    QPushButton.btnPrimary:hover {{
        background-color: #1d4ed8;
    }}

    QPushButton.btnSecondary {{
        background-color: transparent;
        color: {p['text_secondary']};
        border: 1.5px solid {p['border_color']};
        border-radius: 9px;
        padding: 7px 14px;
        font-size: 9.5pt;
        font-weight: 700;
    }}
    QPushButton.btnSecondary:hover {{
        border-color: #2563eb;
        color: #2563eb;
    }}

    QPushButton.pillBtn {{
        background-color: {p['bg_panel_header']};
        color: {p['text_primary']};
        border: 1.5px solid {p['border_color']};
        border-radius: 9px;
        padding: 6px 12px;
        font-size: 10pt;
        font-weight: 800;
    }}
    QPushButton.pillBtn:hover {{
        border-color: #2563eb;
    }}
    QPushButton.pillBtn:checked {{
        background-color: #2563eb;
        color: #ffffff;
        border-color: #2563eb;
    }}

    QFrame#equationPreviewBox {{
        background-color: #f0fdf4;
        border: 2px solid #22c55e;
        border-radius: 11px;
    }}

    QFrame.exampleCard {{
        background-color: {p['bg_panel_header']};
        border: 1.5px solid {p['border_color']};
        border-radius: 12px;
    }}
    QFrame.exampleCard:hover {{
        border: 2px solid #2563eb;
    }}

    QFrame#teacherLockBox {{
        background-color: {p['bg_panel_header']};
        border: 2px dashed #f59e0b;
        border-radius: 13px;
    }}

    QFrame.settingsBox {{
        background-color: {p['bg_panel_header']};
        border: 1px solid {p['border_color']};
        border-radius: 10px;
    }}
    QFrame.settingsBox QLabel {{
        background-color: transparent;
    }}

    QScrollArea {{
        border: none;
        background: transparent;
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p['border_color']};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    """
