"""عناصر الرسم التفاعلية داخل مساحة المخطط الانسيابي (QGraphicsScene)."""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
)
from PyQt5.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsObject,
    QGraphicsPathItem,
    QMenu,
)

from .constants import (
    DEFAULT_COLORS,
    STEP_HIGHLIGHT_COLORS,
    get_decision_visual_glyph,
    get_operator_symbol,
)


def get_node_size(node_type: str):
    if node_type == "decision":
        return 186.0, 110.0
    if node_type == "connector":
        return 58.0, 58.0
    return 176.0, 86.0


def format_process_expr(data: dict, fmt_fn) -> str:
    target = data.get("targetVar", "ج")
    left = fmt_fn(data.get("leftOperand", "أ"))
    op = data.get("operator", "+")
    right = fmt_fn(data.get("rightOperand", "ب"))
    if op == "assign":
        return f"{target} = {left}"
    sym = get_operator_symbol(op)
    return f"{target} = {left} {sym} {right}"


class PortItem(QGraphicsEllipseItem):
    """نقطة توصيل مغناطيسية (دخول / خروج / نعم / لا)."""

    def __init__(self, parent_node, port_type: str, x: float, y: float):
        super().__init__(-8, -8, 16, 16, parent_node)
        self.parent_node = parent_node
        self.port_type = port_type
        self.setPos(x, y)
        self.setZValue(25)
        self.setAcceptHoverEvents(True)
        self._hovered = False
        self._magnetic = False

        if port_type == "in":
            self.base_stroke = QColor("#64748b")
            self.base_fill = QColor("#ffffff")
            self.setToolTip("نقطة دخول السهم")
        elif port_type == "yes":
            self.base_stroke = QColor("#10b981")
            self.base_fill = QColor("#d1fae5")
            self.setToolTip("اسحب من هنا لتوصيل مسار (نعم)")
        elif port_type == "no":
            self.base_stroke = QColor("#ef4444")
            self.base_fill = QColor("#fee2e2")
            self.setToolTip("اسحب من هنا لتوصيل مسار (لا)")
        else:
            self.base_stroke = QColor("#2563eb")
            self.base_fill = QColor("#ffffff")
            self.setToolTip("اسحب من هنا لتوصيل سهم إلى الشكل التالي")

        if port_type in ("out", "yes", "no"):
            self.setCursor(Qt.CrossCursor)

        self._update_style()

    def set_magnetic(self, active: bool):
        self._magnetic = active
        self._update_style()

    def _update_style(self):
        if self._hovered or self._magnetic:
            self.setScale(1.38)
            self.setBrush(QBrush(self.base_stroke))
            self.setPen(QPen(QColor("#ffffff"), 2.2))
        else:
            self.setScale(1.0)
            self.setBrush(QBrush(self.base_fill))
            self.setPen(QPen(self.base_stroke, 2.8))

    def hoverEnterEvent(self, event):
        self._hovered = True
        self._update_style()
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self._hovered = False
        self._update_style()
        super().hoverLeaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.port_type in ("out", "yes", "no"):
            canvas_view = self.parent_node.canvas_view
            if canvas_view:
                canvas_view.start_arrow_drag(self.parent_node, self.port_type)
            event.accept()
            return
        super().mousePressEvent(event)


class FlowNodeItem(QGraphicsObject):
    """الشكل الهندسي القابل للتحريك والتحرير والتنفيذ."""

    def __init__(self, node_id: str, node_type: str, x: float, y: float, data: dict, canvas_view):
        super().__init__()
        self.node_id = node_id
        self.node_type = node_type
        self.data = data
        self.canvas_view = canvas_view
        self.w, self.h = get_node_size(node_type)

        self.is_executing = False
        self.is_executed = False
        self.step_badge_text = ""
        self.exec_fill_color = None
        self._drag_start_pos = None

        self.setPos(x, y)
        self.setZValue(10)
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setCursor(Qt.OpenHandCursor)
        self.setAcceptHoverEvents(True)

        self.ports = {}
        self._create_ports()

    def _create_ports(self):
        if self.node_type != "start":
            self.ports["in"] = PortItem(self, "in", self.w / 2.0, 4.0)
        if self.node_type == "decision":
            self.ports["yes"] = PortItem(self, "yes", self.w / 2.0, self.h - 4.0)
            self.ports["no"] = PortItem(self, "no", 5.0, self.h / 2.0)
        elif self.node_type != "end":
            self.ports["out"] = PortItem(self, "out", self.w / 2.0, self.h - 4.0)

    def get_port_scene_pos(self, port_type: str) -> QPointF:
        if port_type == "in":
            return QPointF(self.x() + self.w / 2.0, self.y() + 4.0)
        if port_type == "no":
            return QPointF(self.x() + 5.0, self.y() + self.h / 2.0)
        return QPointF(self.x() + self.w / 2.0, self.y() + self.h - 4.0)

    def set_exec_state(self, executing: bool, executed: bool, badge_text: str = "", color_idx: int = 0):
        self.is_executing = executing
        self.is_executed = executed
        if badge_text:
            self.step_badge_text = badge_text
        if executed or executing:
            self.exec_fill_color = QColor(STEP_HIGHLIGHT_COLORS[color_idx % len(STEP_HIGHLIGHT_COLORS)])
            self.exec_fill_color.setAlphaF(0.92)
        else:
            self.exec_fill_color = None
        self.setZValue(22 if executing else 10)
        self.update()

    def clear_exec_state(self):
        self.is_executing = False
        self.is_executed = False
        self.step_badge_text = ""
        self.exec_fill_color = None
        self.setZValue(10)
        self.update()

    def boundingRect(self) -> QRectF:
        # هامش لشارة الخطوة وتسميات نعم/لا وتوهج التحديد
        return QRectF(-36, -24, self.w + 64, self.h + 52)

    def shape(self) -> QPainterPath:
        path = QPainterPath()
        path.addRect(QRectF(0, 0, self.w, self.h))
        return path

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing, True)
        settings = self.canvas_view.settings_manager.settings
        fmt_fn = self.canvas_view.settings_manager.format_num
        theme = settings.get("theme", "light")

        base_hex = settings.get("colors", {}).get(self.node_type, DEFAULT_COLORS.get(self.node_type, "#2563eb"))
        stroke_col = QColor(base_hex)
        stroke_w = 3.5 if theme == "projector" else 2.6

        if self.exec_fill_color is not None:
            fill_col = self.exec_fill_color
        else:
            fill_col = QColor(base_hex)
            fill_col.setAlphaF(0.24 if theme == "dark" else 0.16)

        # هالة التوهج أثناء التنفيذ أو التحديد
        if self.is_executing:
            glow_pen = QPen(QColor("#facc15"), stroke_w + 5.5)
            glow_pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(glow_pen)
            painter.setBrush(Qt.NoBrush)
            self._draw_geometry(painter)
        elif self.isSelected():
            sel_pen = QPen(QColor("#2563eb"), stroke_w + 3.5)
            sel_pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(sel_pen)
            painter.setBrush(Qt.NoBrush)
            self._draw_geometry(painter)

        # رسم الشكل الأساسي
        pen = QPen(stroke_col, stroke_w)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(QBrush(fill_col))
        self._draw_geometry(painter)

        # خط النص داخل الشكل
        font_family = settings.get("fontFamily", "Segoe UI")
        font_size = int(settings.get("fontSize", 13))
        if theme == "projector":
            font_size = max(font_size, 15)
        text_color = QColor(settings.get("shapeTextColor", "#0f172a"))
        if theme == "dark" and self.exec_fill_color is None and text_color.lightness() < 80:
            text_color = QColor("#f8fafc")

        font = QFont(font_family, font_size, QFont.Bold)
        painter.setFont(font)
        painter.setPen(text_color)

        self._draw_node_text(painter, font, fmt_fn)

        # تسميات مخرجات شكل القرار (نعم / لا)
        if self.node_type == "decision":
            lbl_font = QFont(font_family, 9, QFont.Bold)
            painter.setFont(lbl_font)
            painter.setPen(QColor("#059669"))
            painter.drawText(QRectF(self.w / 2.0 + 10, self.h - 2, 42, 20), Qt.AlignLeft | Qt.AlignVCenter, "نعم")
            painter.setPen(QColor("#dc2626"))
            painter.drawText(QRectF(-30, self.h / 2.0 - 25, 32, 20), Qt.AlignCenter, "لا")

        # شارة رقم الخطوة عند التنفيذ
        if (self.is_executed or self.is_executing) and self.step_badge_text:
            badge_font = QFont(font_family, 8, QFont.Bold)
            painter.setFont(badge_font)
            fm = QFontMetrics(badge_font)
            bw = max(36, fm.horizontalAdvance(self.step_badge_text) + 14)
            bh = 20
            badge_rect = QRectF(self.w - bw + 8, -12, bw, bh)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor("#d97706")))
            painter.drawRoundedRect(badge_rect, 10, 10)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(badge_rect, Qt.AlignCenter, self.step_badge_text)

    def _draw_geometry(self, painter: QPainter):
        if self.node_type in ("start", "end"):
            painter.drawEllipse(QRectF(5, 5, self.w - 10, self.h - 10))
        elif self.node_type in ("input", "output"):
            poly = QPolygonF(
                [
                    QPointF(28, 5),
                    QPointF(self.w - 5, 5),
                    QPointF(self.w - 28, self.h - 5),
                    QPointF(5, self.h - 5),
                ]
            )
            painter.drawPolygon(poly)
        elif self.node_type == "process":
            painter.drawRoundedRect(QRectF(5, 5, self.w - 10, self.h - 10), 8, 8)
        elif self.node_type == "decision":
            poly = QPolygonF(
                [
                    QPointF(self.w / 2.0, 5),
                    QPointF(self.w - 5, self.h / 2.0),
                    QPointF(self.w / 2.0, self.h - 5),
                    QPointF(5, self.h / 2.0),
                ]
            )
            painter.drawPolygon(poly)
        elif self.node_type == "connector":
            painter.drawEllipse(QRectF(5, 5, self.w - 10, self.h - 10))

    def _draw_node_text(self, painter: QPainter, font: QFont, fmt_fn):
        d = self.data or {}
        rect = QRectF(16, 8, self.w - 32, self.h - 16)

        if self.node_type == "start":
            painter.drawText(rect, Qt.AlignCenter, d.get("label", "بداية"))
        elif self.node_type == "end":
            painter.drawText(rect, Qt.AlignCenter, d.get("label", "نهاية"))
        elif self.node_type == "connector":
            painter.drawText(QRectF(0, 0, self.w, self.h), Qt.AlignCenter, "●")
        elif self.node_type == "input":
            vars_list = d.get("vars") or [{"name": "أ", "mode": "fixed", "value": 2}]
            lines = ["إدخال"]
            for v in vars_list:
                if v.get("mode") == "prompt":
                    lines.append(f"اقرأ {v.get('name', 'أ')}")
                else:
                    lines.append(f"{v.get('name', 'أ')}={fmt_fn(v.get('value', 0))}")
            if len(lines) >= 3:
                small_font = QFont(font.family(), max(9, font.pointSize() - 2), QFont.Bold)
                painter.setFont(small_font)
            painter.drawText(QRectF(18, 4, self.w - 36, self.h - 8), Qt.AlignCenter | Qt.TextWordWrap, "\n".join(lines))
            painter.setFont(font)
        elif self.node_type == "process":
            expr = format_process_expr(d, fmt_fn)
            painter.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, expr)
        elif self.node_type == "decision":
            # رسم الأجزاء الثلاثة من اليسار لليمين لمنع انعكاس رموز المقارنة مع العربية
            first = str(fmt_fn(d.get("leftOperand", "ج")))
            second = str(fmt_fn(d.get("rightOperand", "10")))
            glyph = get_decision_visual_glyph(d.get("comparator", ">"))
            fm = QFontMetrics(font)
            gap = "  "
            w_second = fm.horizontalAdvance(second)
            w_mid = fm.horizontalAdvance(gap + glyph + gap)
            w_first = fm.horizontalAdvance(first)
            total_w = w_second + w_mid + w_first
            start_x = (self.w - total_w) / 2.0
            cy = (self.h + fm.ascent() - fm.descent()) / 2.0
            painter.drawText(QPointF(start_x, cy), second)
            painter.drawText(QPointF(start_x + w_second, cy), gap + glyph + gap)
            painter.drawText(QPointF(start_x + w_second + w_mid, cy), first)
        elif self.node_type == "output":
            if d.get("outputType") == "text":
                text = f'اطبع\n"{d.get("customText", "نتيجة")}"'
            else:
                text = f'اطبع\n{d.get("varName", "ج")}'
            painter.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, text)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange and self.canvas_view:
            nx = max(10.0, float(value.x()))
            ny = max(10.0, float(value.y()))
            if self.canvas_view.settings_manager.settings.get("gridMode") == "both":
                nx = round(nx / 12.0) * 12.0
                ny = round(ny / 12.0) * 12.0
            return QPointF(nx, ny)
        if change == QGraphicsItem.ItemPositionHasChanged and self.canvas_view:
            self.canvas_view.update_connections_for_node(self.node_id)
        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        self._drag_start_pos = self.pos()
        self.setCursor(Qt.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self.setCursor(Qt.OpenHandCursor)
        if self._drag_start_pos is not None and self._drag_start_pos != self.pos():
            self.canvas_view.save_history_state()
        self._drag_start_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self.node_type != "connector" and self.canvas_view:
            self.canvas_view.nodeEditRequested.emit(self.node_id)
        event.accept()

    def contextMenuEvent(self, event):
        menu = QMenu()
        menu.setLayoutDirection(Qt.RightToLeft)
        edit_act = None
        cycle_act = None
        if self.node_type != "connector":
            edit_act = menu.addAction("✏️ تعديل الشكل")
        if self.node_type in ("process", "decision"):
            cycle_act = menu.addAction("🔄 تغيير العملية بسرعة")
        del_act = menu.addAction("🗑️ حذف الشكل")
        chosen = menu.exec_(event.screenPos())
        if chosen == edit_act and edit_act is not None:
            self.canvas_view.nodeEditRequested.emit(self.node_id)
        elif chosen == cycle_act and cycle_act is not None:
            self.canvas_view.cycle_node_operator(self.node_id)
        elif chosen == del_act:
            self.canvas_view.delete_node(self.node_id)


def compute_connection_path(from_node: FlowNodeItem, from_port: str, to_node: FlowNodeItem) -> QPainterPath:
    """حساب مسار السهم الذكي (نازل، تفرع لا لليسار، أو التفاف حلقة تكرارية للأعلى)."""
    start_pt = from_node.get_port_scene_pos(from_port)
    from_cy = from_node.y() + from_node.h / 2.0
    to_cy = to_node.y() + to_node.h / 2.0
    to_top = to_node.get_port_scene_pos("in")

    path = QPainterPath()
    path.moveTo(start_pt)

    # 1. فرع "لا" الخارج من يسار المعين
    if from_port == "no":
        to_right_x = to_node.x() + to_node.w - 4.0
        if to_node.x() + to_node.w <= from_node.x() + 20.0 and abs(to_cy - from_cy) < 65.0:
            path.lineTo(QPointF(to_right_x, start_pt.y()))
            return path
        path.lineTo(QPointF(to_top.x(), start_pt.y()))
        path.lineTo(to_top)
        return path

    # 2. سهم حلقة تكرارية صاعد للأعلى
    if to_node.y() <= from_node.y():
        from_top_x = from_node.x() + from_node.w / 2.0
        from_top_y = from_node.y() + 4.0
        path = QPainterPath()
        if from_node.x() + from_node.w < to_node.x() + 30.0:
            path.moveTo(QPointF(from_top_x, from_top_y))
            path.lineTo(QPointF(from_top_x, to_cy))
            path.lineTo(QPointF(to_node.x() + 4.0, to_cy))
            return path
        loop_left_x = min(from_node.x(), to_node.x()) - 55.0
        path.moveTo(start_pt)
        path.lineTo(QPointF(start_pt.x(), start_pt.y() + 22.0))
        path.lineTo(QPointF(loop_left_x, start_pt.y() + 22.0))
        path.lineTo(QPointF(loop_left_x, to_cy))
        path.lineTo(QPointF(to_node.x() + 4.0, to_cy))
        return path

    # 3. سهم عادي نازل للأسفل
    if abs(start_pt.x() - to_top.x()) < 8.0:
        path.lineTo(to_top)
        return path

    mid_y = (start_pt.y() + to_top.y()) / 2.0
    path.lineTo(QPointF(start_pt.x(), mid_y))
    path.lineTo(QPointF(to_top.x(), mid_y))
    path.lineTo(to_top)
    return path


class ConnectionItem(QGraphicsPathItem):
    """سهم الربط بين شكلين مع رأس سهم مثلثي."""

    def __init__(self, conn_id: str, from_node: FlowNodeItem, from_port: str, to_node: FlowNodeItem, canvas_view):
        super().__init__()
        self.conn_id = conn_id
        self.from_node = from_node
        self.from_port = from_port or "out"
        self.to_node = to_node
        self.canvas_view = canvas_view
        self.active_flow = False
        self.setZValue(5)
        self.setFlags(QGraphicsItem.ItemIsSelectable)
        self.setCursor(Qt.PointingHandCursor)
        self.update_path()

    def update_path(self):
        self.setPath(compute_connection_path(self.from_node, self.from_port, self.to_node))
        self.update()

    def set_active_flow(self, active: bool):
        self.active_flow = active
        self.update()

    def boundingRect(self) -> QRectF:
        return super().boundingRect().adjusted(-14, -14, 14, 14)

    def shape(self) -> QPainterPath:
        stroker = QPainterPathStroker()
        stroker.setWidth(18.0)
        return stroker.createStroke(self.path())

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing, True)
        theme = self.canvas_view.settings_manager.settings.get("theme", "light")
        if self.active_flow:
            color = QColor("#f59e0b")
            width = 4.2
            pen = QPen(color, width, Qt.DashLine, Qt.RoundCap, Qt.RoundJoin)
        elif self.isSelected():
            color = QColor("#2563eb")
            width = 3.8
            pen = QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        else:
            if theme == "dark":
                color = QColor("#94a3b8")
            elif theme == "projector":
                color = QColor("#0f172a")
            else:
                color = QColor("#475569")
            width = 3.4 if theme == "projector" else 2.8
            pen = QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        path = self.path()
        painter.drawPath(path)

        # رسم رأس السهم المثلثي عند نهاية المسار
        if path.length() > 8.0:
            end_pt = path.pointAtPercent(1.0)
            angle = math.radians(-path.angleAtPercent(0.99))
            arrow_len = 11.0
            p1 = QPointF(
                end_pt.x() - arrow_len * math.cos(angle - math.pi / 6),
                end_pt.y() - arrow_len * math.sin(angle - math.pi / 6),
            )
            p2 = QPointF(
                end_pt.x() - arrow_len * math.cos(angle + math.pi / 6),
                end_pt.y() - arrow_len * math.sin(angle + math.pi / 6),
            )
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(color))
            painter.drawPolygon(QPolygonF([end_pt, p1, p2]))

    def contextMenuEvent(self, event):
        menu = QMenu()
        menu.setLayoutDirection(Qt.RightToLeft)
        del_act = menu.addAction("🗑️ حذف السهم")
        if menu.exec_(event.screenPos()) == del_act:
            self.canvas_view.delete_connection(self.conn_id)


class RunnerDotItem(QGraphicsEllipseItem):
    """النقطة المضيئة المتحركة على طول الأسهم أثناء التنفيذ."""

    def __init__(self):
        super().__init__(-8, -8, 16, 16)
        self.setBrush(QBrush(QColor("#facc15")))
        self.setPen(QPen(QColor("#d97706"), 2.5))
        self.setZValue(35)
        self.setVisible(False)
