"""لوحة الأشكال الهندسية القابلة للسحب والإفلات أو الإضافة بالنقر."""

from PyQt5.QtCore import QByteArray, QMimeData, QPoint, QPointF, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QDrag, QFont, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from ..constants import DEFAULT_COLORS, SHAPE_DEFS


class ShapeIconWidget(QWidget):
    """أيقونة مصغرة مرسومة بدقة لكل شكل هندسي داخل قائمة الأشكال."""

    def __init__(self, shape_type: str, settings_manager, parent=None):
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
        if self.shape_type in ("start", "end"):
            painter.drawEllipse(QRectF(4, 3, 54, 32))
            text = "بداية" if self.shape_type == "start" else "نهاية"
        elif self.shape_type in ("input", "output"):
            poly = QPolygonF([QPointF(13, 4), QPointF(59, 4), QPointF(49, 34), QPointF(3, 34)])
            painter.drawPolygon(poly)
            text = "إدخال" if self.shape_type == "input" else "اطبع"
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

    def __init__(self, shape_type: str, title: str, desc: str, settings_manager, on_click, parent=None):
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


class ShapesPaletteWidget(QFrame):
    shapeClicked = pyqtSignal(str)

    def __init__(self, settings_manager, parent=None):
        super().__init__(parent)
        self.setProperty("class", "panel")
        self.setFixedWidth(242)
        lay = QVBoxLayout(self)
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

        self.palette_cards: list[ShapePaletteCard] = []
        for shape_type, title, desc in SHAPE_DEFS:
            card = ShapePaletteCard(shape_type, title, desc, settings_manager, self.shapeClicked.emit)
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

    def refresh_icons(self):
        for card in self.palette_cards:
            card.icon_widget.update()
