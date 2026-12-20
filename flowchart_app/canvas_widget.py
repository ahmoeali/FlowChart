"""مساحة الرسم التفاعلية (QGraphicsView) مع السحب والإفلات والتراجع وحفظ .flow وتصدير PNG."""

import copy
import json
import time

from PyQt5.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
)
from PyQt5.QtWidgets import QGraphicsPathItem, QGraphicsScene, QGraphicsView

from .constants import DEFAULT_COLORS, get_decision_visual_glyph
from .graphics_items import (
    ConnectionItem,
    FlowNodeItem,
    RunnerDotItem,
    format_process_expr,
    get_node_size,
)
from .styles import get_theme_palette


def get_default_node_data(node_type: str) -> dict:
    if node_type == "start":
        return {"label": "بداية"}
    if node_type == "end":
        return {"label": "نهاية"}
    if node_type == "input":
        return {
            "vars": [
                {"name": "أ", "mode": "fixed", "value": 2},
                {"name": "ب", "mode": "fixed", "value": 3},
            ]
        }
    if node_type == "process":
        return {"targetVar": "ج", "leftOperand": "أ", "operator": "+", "rightOperand": "ب"}
    if node_type == "decision":
        return {"leftOperand": "ج", "comparator": ">", "rightOperand": "10"}
    if node_type == "output":
        return {"outputType": "var", "varName": "ج", "customText": ""}
    return {}


class FlowCanvasWidget(QGraphicsView):
    nodeEditRequested = pyqtSignal(str)
    selectionChangedCustom = pyqtSignal(object)  # FlowNodeItem | None
    graphChanged = pyqtSignal()
    historyStateChanged = pyqtSignal(bool, bool)  # can_undo, can_redo
    zoomChanged = pyqtSignal(int)
    toastRequested = pyqtSignal(str, str)

    def __init__(self, settings_manager, parent=None):
        super().__init__(parent)
        self.settings_manager = settings_manager
        self.autosave_file = settings_manager.data_dir / "autosave.flow"

        # إبقاء اتجاه إحداثيات المشهد LTR لتطابق صيغة ملفات .flow مباشرة
        self.setLayoutDirection(Qt.LeftToRight)

        self.scene = QGraphicsScene(0, 0, 760, 760, self)
        self.setScene(self.scene)
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setAcceptDrops(True)
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        self.node_items = {}  # id -> FlowNodeItem
        self.conn_items = {}  # id -> ConnectionItem
        self.runner_dot = RunnerDotItem()
        self.scene.addItem(self.runner_dot)

        self.zoom_scale = 1.0
        self.history_stack = []
        self.history_index = -1

        # حالة سحب سهم جديد
        self._dragging_arrow = None  # dict: from_node, from_port, temp_item, hover_target
        self.scene.selectionChanged.connect(self._on_scene_selection_changed)

    def _on_scene_selection_changed(self):
        selected_nodes = [it for it in self.scene.selectedItems() if isinstance(it, FlowNodeItem)]
        self.selectionChangedCustom.emit(selected_nodes[0] if selected_nodes else None)

    def drawBackground(self, painter: QPainter, rect: QRectF):
        settings = self.settings_manager.settings
        p = get_theme_palette(settings.get("theme", "light"))
        painter.fillRect(rect, QColor(p["bg_canvas"]))

        if settings.get("gridMode") != "none":
            step = 24
            left = int(rect.left()) - (int(rect.left()) % step)
            top = int(rect.top()) - (int(rect.top()) % step)
            painter.setPen(QPen(QColor(p["grid_color"]), 2.0, Qt.SolidLine, Qt.RoundCap))
            for x in range(left, int(rect.right()) + step, step):
                for y in range(top, int(rect.bottom()) + step, step):
                    painter.drawPoint(x, y)

    # ===== التكبير والتصغير =====
    def set_zoom(self, new_scale: float):
        self.zoom_scale = max(0.6, min(1.5, round(new_scale, 2)))
        self.resetTransform()
        self.scale(self.zoom_scale, self.zoom_scale)
        self.zoomChanged.emit(int(round(self.zoom_scale * 100)))

    def zoom_in(self):
        self.set_zoom(self.zoom_scale + 0.1)

    def zoom_out(self):
        self.set_zoom(self.zoom_scale - 0.1)

    def zoom_reset(self):
        self.set_zoom(1.0)
        self.verticalScrollBar().setValue(0)

    # ===== السحب والإفلات من قائمة الأشكال =====
    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat("application/x-flowchart-shape"):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat("application/x-flowchart-shape"):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        if event.mimeData().hasFormat("application/x-flowchart-shape"):
            shape_type = bytes(event.mimeData().data("application/x-flowchart-shape")).decode("utf-8")
            scene_pos = self.mapToScene(event.pos())
            w, h = get_node_size(shape_type)
            self.add_new_shape(shape_type, scene_pos.x() - w / 2.0, scene_pos.y() - h / 2.0, auto_from=None)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    # ===== توصيل الأسهم المغناطيسي =====
    def start_arrow_drag(self, from_node: FlowNodeItem, from_port: str):
        start_pt = from_node.get_port_scene_pos(from_port)
        temp_item = QGraphicsPathItem()
        pen = QPen(QColor("#2563eb"), 3.0, Qt.DashLine, Qt.RoundCap)
        temp_item.setPen(pen)
        temp_item.setZValue(30)
        path = QPainterPath()
        path.moveTo(start_pt)
        path.lineTo(start_pt)
        temp_item.setPath(path)
        self.scene.addItem(temp_item)

        self._dragging_arrow = {
            "from_node": from_node,
            "from_port": from_port,
            "start_pt": start_pt,
            "temp_item": temp_item,
            "hover_target": None,
        }

    def mouseMoveEvent(self, event):
        if self._dragging_arrow:
            pos = self.mapToScene(event.pos())
            from_node = self._dragging_arrow["from_node"]
            target = None
            for node in self.node_items.values():
                if node.node_id == from_node.node_id or node.node_type == "start":
                    continue
                if (
                    node.x() - 22 <= pos.x() <= node.x() + node.w + 22
                    and node.y() - 24 <= pos.y() <= node.y() + node.h + 18
                ):
                    target = node
                    break

            for node in self.node_items.values():
                if "in" in node.ports:
                    node.ports["in"].set_magnetic(node is target)

            self._dragging_arrow["hover_target"] = target
            end_pt = target.get_port_scene_pos("in") if target else pos
            path = QPainterPath()
            path.moveTo(self._dragging_arrow["start_pt"])
            path.lineTo(end_pt)
            self._dragging_arrow["temp_item"].setPath(path)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._dragging_arrow:
            drag = self._dragging_arrow
            self._dragging_arrow = None
            self.scene.removeItem(drag["temp_item"])
            for node in self.node_items.values():
                if "in" in node.ports:
                    node.ports["in"].set_magnetic(False)
            if drag["hover_target"] is not None:
                self.add_connection(
                    drag["from_node"].node_id,
                    drag["from_port"],
                    drag["hover_target"].node_id,
                )
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            items = list(self.scene.selectedItems())
            if items:
                it = items[0]
                if isinstance(it, FlowNodeItem):
                    self.delete_node(it.node_id)
                elif isinstance(it, ConnectionItem):
                    self.delete_connection(it.conn_id)
                event.accept()
                return
        super().keyPressEvent(event)

    # ===== عمليات الرسم =====
    def add_shape_auto(self, shape_type: str):
        selected = [it for it in self.scene.selectedItems() if isinstance(it, FlowNodeItem)]
        ref_node = selected[0] if selected else (list(self.node_items.values())[-1] if self.node_items else None)
        if ref_node:
            nx = ref_node.x()
            ny = ref_node.y() + ref_node.h + 36
        else:
            nx, ny = 290, 40
        self.add_new_shape(shape_type, nx, ny, auto_from=ref_node)

    def add_new_shape(self, shape_type: str, x: float, y: float, auto_from=None):
        if shape_type == "start":
            for n in self.node_items.values():
                if n.node_type == "start":
                    self.select_node(n.node_id)
                    self.toastRequested.emit("يوجد شكل (بداية) بالفعل في المخطط! تم تحديده لك.", "info")
                    return

        if self.settings_manager.settings.get("gridMode") == "both":
            x = round(max(20.0, x) / 12.0) * 12.0
            y = round(max(20.0, y) / 12.0) * 12.0
        else:
            x = max(20.0, x)
            y = max(20.0, y)

        node_id = f"node_{int(time.time() * 1000)}_{len(self.node_items)}"
        node = FlowNodeItem(node_id, shape_type, x, y, get_default_node_data(shape_type), self)
        self.scene.addItem(node)
        self.node_items[node_id] = node

        # توصيل تلقائي ذكي
        if auto_from is not None and auto_from.node_type != "end" and shape_type != "start":
            port = "yes" if auto_from.node_type == "decision" else "out"
            exists = any(c.from_node.node_id == auto_from.node_id and c.from_port == port for c in self.conn_items.values())
            if not exists:
                self._create_connection_item(
                    f"conn_{int(time.time() * 1000)}_{len(self.conn_items)}",
                    auto_from.node_id,
                    port,
                    node_id,
                )
        elif shape_type != "start":
            for cand in self.node_items.values():
                if (
                    cand.node_id != node_id
                    and cand.node_type != "end"
                    and abs(cand.x() - node.x()) < 90
                    and node.y() > cand.y()
                    and node.y() - cand.y() < 190
                ):
                    port = "yes" if cand.node_type == "decision" else "out"
                    exists = any(
                        c.from_node.node_id == cand.node_id and c.from_port in ("out", "yes")
                        for c in self.conn_items.values()
                    )
                    if not exists:
                        self._create_connection_item(
                            f"conn_{int(time.time() * 1000)}_{len(self.conn_items)}",
                            cand.node_id,
                            port,
                            node_id,
                        )
                        break

        self.select_node(node_id)
        self.save_history_state()
        self.settings_manager.play_sound("pop")

    def _create_connection_item(self, conn_id: str, from_id: str, from_port: str, to_id: str):
        fn = self.node_items.get(from_id)
        tn = self.node_items.get(to_id)
        if not fn or not tn:
            return
        item = ConnectionItem(conn_id, fn, from_port, tn, self)
        self.scene.addItem(item)
        self.conn_items[conn_id] = item

    def add_connection(self, from_id: str, from_port: str, to_id: str):
        if from_id == to_id:
            return
        to_remove = [
            cid
            for cid, c in self.conn_items.items()
            if c.from_node.node_id == from_id and c.from_port == from_port
        ]
        for cid in to_remove:
            self.scene.removeItem(self.conn_items.pop(cid))
        conn_id = f"conn_{int(time.time() * 1000)}_{len(self.conn_items)}"
        self._create_connection_item(conn_id, from_id, from_port, to_id)
        self.save_history_state()
        self.settings_manager.play_sound("pop")

    def update_connections_for_node(self, node_id: str):
        for conn in self.conn_items.values():
            if conn.from_node.node_id == node_id or conn.to_node.node_id == node_id:
                conn.update_path()

    def delete_node(self, node_id: str):
        node = self.node_items.pop(node_id, None)
        if not node:
            return
        to_remove = [
            cid
            for cid, c in self.conn_items.items()
            if c.from_node.node_id == node_id or c.to_node.node_id == node_id
        ]
        for cid in to_remove:
            self.scene.removeItem(self.conn_items.pop(cid))
        self.scene.removeItem(node)
        self.save_history_state()

    def delete_connection(self, conn_id: str):
        conn = self.conn_items.pop(conn_id, None)
        if not conn:
            return
        self.scene.removeItem(conn)
        self.save_history_state()

    def cycle_node_operator(self, node_id: str):
        node = self.node_items.get(node_id)
        if not node:
            return
        changed = False
        if node.node_type == "process":
            order = ["+", "-", "*", "/"]
            cur = node.data.get("operator", "+")
            idx = order.index(cur) if cur in order else -1
            node.data["operator"] = order[(idx + 1) % len(order)]
            changed = True
        elif node.node_type == "decision":
            order = [">", "<", "==", ">=", "<=", "!="]
            cur = node.data.get("comparator", ">")
            idx = order.index(cur) if cur in order else -1
            node.data["comparator"] = order[(idx + 1) % len(order)]
            changed = True
        if changed:
            node.update()
            self.save_history_state()
            self.settings_manager.play_sound("pop")

    def select_node(self, node_id: str):
        self.scene.clearSelection()
        node = self.node_items.get(node_id)
        if node:
            node.setSelected(True)

    def clear_execution_highlights(self):
        self.runner_dot.setVisible(False)
        for node in self.node_items.values():
            node.clear_exec_state()
        for conn in self.conn_items.values():
            conn.set_active_flow(False)

    def refresh_visuals(self):
        self.scene.update()
        self.viewport().update()

    # ===== استيراد / تصدير بيانات المخطط والتراجع والإعادة =====
    def export_graph_data(self) -> dict:
        nodes_data = [
            {
                "id": n.node_id,
                "type": n.node_type,
                "x": n.x(),
                "y": n.y(),
                "data": copy.deepcopy(n.data),
            }
            for n in self.node_items.values()
        ]
        conns_data = [
            {
                "id": c.conn_id,
                "from": c.from_node.node_id,
                "fromPort": c.from_port,
                "to": c.to_node.node_id,
            }
            for c in self.conn_items.values()
        ]
        return {"nodes": nodes_data, "connections": conns_data}

    def load_graph_data(self, graph_data: dict, push_history: bool = True):
        self.scene.clearSelection()
        for conn in list(self.conn_items.values()):
            self.scene.removeItem(conn)
        for node in list(self.node_items.values()):
            self.scene.removeItem(node)
        self.conn_items.clear()
        self.node_items.clear()
        self.runner_dot.setVisible(False)

        for n in graph_data.get("nodes", []):
            item = FlowNodeItem(
                n["id"],
                n["type"],
                float(n.get("x", 290)),
                float(n.get("y", 40)),
                copy.deepcopy(n.get("data", {})),
                self,
            )
            self.scene.addItem(item)
            self.node_items[item.node_id] = item

        for c in graph_data.get("connections", []):
            self._create_connection_item(
                c["id"],
                c["from"],
                c.get("fromPort", "out"),
                c["to"],
            )

        if push_history:
            self.save_history_state()
        else:
            self.graphChanged.emit()
        self.refresh_visuals()

    def save_history_state(self):
        snapshot = json.dumps(self.export_graph_data(), ensure_ascii=False)
        if self.history_index >= 0 and self.history_stack[self.history_index] == snapshot:
            return
        self.history_stack = self.history_stack[: self.history_index + 1]
        self.history_stack.append(snapshot)
        if len(self.history_stack) > 50:
            self.history_stack.pop(0)
        self.history_index = len(self.history_stack) - 1
        self._emit_history_flags()

        try:
            self.autosave_file.write_text(snapshot, encoding="utf-8")
        except Exception:
            pass
        self.graphChanged.emit()

    def _emit_history_flags(self):
        self.historyStateChanged.emit(
            self.history_index > 0,
            self.history_index < len(self.history_stack) - 1,
        )

    def undo(self):
        if self.history_index <= 0:
            return
        self.history_index -= 1
        self.load_graph_data(json.loads(self.history_stack[self.history_index]), push_history=False)
        self._emit_history_flags()

    def redo(self):
        if self.history_index >= len(self.history_stack) - 1:
            return
        self.history_index += 1
        self.load_graph_data(json.loads(self.history_stack[self.history_index]), push_history=False)
        self._emit_history_flags()

    def load_autosave_if_exists(self) -> bool:
        if self.autosave_file.exists():
            try:
                data = json.loads(self.autosave_file.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("nodes"):
                    self.load_graph_data(data, push_history=True)
                    return True
            except Exception:
                pass
        return False

    # ===== حفظ وفتح ملفات .flow =====
    def save_flow_file(self, filepath: str):
        payload = {
            "app": "FlowChart_School_v1",
            "savedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "studentInfo": copy.deepcopy(self.settings_manager.student_info),
            "graph": self.export_graph_data(),
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def open_flow_file(self, filepath: str):
        with open(filepath, "r", encoding="utf-8") as f:
            parsed = json.load(f)
        graph_data = parsed.get("graph", parsed)
        if not isinstance(graph_data, dict) or not isinstance(graph_data.get("nodes"), list):
            raise ValueError("Invalid .flow file")
        if isinstance(parsed.get("studentInfo"), dict):
            self.settings_manager.set_student_info(parsed["studentInfo"])
        self.load_graph_data(graph_data, push_history=True)

    # ===== تصدير صورة PNG عالية الدقة =====
    def export_png(self, filepath: str, exec_state: dict) -> bool:
        if not self.node_items:
            return False

        settings = self.settings_manager.settings
        student = self.settings_manager.student_info
        fmt_fn = self.settings_manager.format_num

        img = QImage(1280, 860, QImage.Format_ARGB32)
        img.fill(QColor("#f8fafc"))
        painter = QPainter(img)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        # الترويسة العلوية
        painter.fillRect(0, 0, 1280, 78, QColor("#1e3a8a"))
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 16, QFont.Bold))
        painter.drawText(QRectF(28, 10, 1224, 34), Qt.AlignRight | Qt.AlignVCenter, f"💠 {settings.get('schoolName', '')}")

        painter.setFont(QFont("Segoe UI", 12, QFont.Bold))
        st_line = (
            f"الطالب: {student.get('name') or 'غير محدد'}   |   "
            f"الصف: {student.get('className') or 'غير محدد'}   |   "
            f"العنوان: {student.get('projectTitle') or 'مخطط انسيابي'}"
        )
        painter.drawText(QRectF(28, 44, 1224, 28), Qt.AlignRight | Qt.AlignVCenter, st_line)

        # إطارات اللوحات
        painter.setPen(QPen(QColor("#cbd5e1"), 2))
        painter.setBrush(QBrush(QColor("#ffffff")))
        painter.drawRoundedRect(360, 96, 896, 740, 12, 12)
        painter.drawRoundedRect(24, 96, 316, 740, 12, 12)

        # سجل العمليات والنواتج والقيم الحالية على اليسار
        painter.setPen(QColor("#1e293b"))
        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
        painter.drawText(QRectF(24, 108, 316, 30), Qt.AlignCenter, "⚙️ العمليات المنفذة")
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        y = 144
        for op in exec_state.get("operations_log", [])[:7]:
            painter.drawText(QRectF(40, y, 284, 24), Qt.AlignRight | Qt.AlignVCenter, f"{fmt_fn(op['num'])} |  {op['text']}")
            y += 26

        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
        painter.drawText(QRectF(24, 348, 316, 30), Qt.AlignCenter, "📈 النواتج")
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        y = 384
        for res in exec_state.get("results_log", [])[:7]:
            painter.drawText(QRectF(40, y, 284, 24), Qt.AlignRight | Qt.AlignVCenter, f"{fmt_fn(res['num'])} |  {res['text']}")
            y += 26

        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
        painter.drawText(QRectF(24, 588, 316, 30), Qt.AlignCenter, "📦 القيم النهائية والمخرجات")
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        y = 624
        for k, v in exec_state.get("variables", {}).items():
            painter.drawText(QRectF(40, y, 284, 24), Qt.AlignRight | Qt.AlignVCenter, f"{k} = {fmt_fn(v)}")
            y += 26

        # رسم المخطط نفسه في المنطقة اليمنى
        items_rect = self.scene.itemsBoundingRect().adjusted(-20, -20, 20, 20)
        target_rect = QRectF(380, 114, 856, 704)
        self.scene.clearSelection()
        was_dot = self.runner_dot.isVisible()
        self.runner_dot.setVisible(False)
        self.scene.render(painter, target_rect, items_rect, Qt.KeepAspectRatio)
        self.runner_dot.setVisible(was_dot)

        painter.end()
        return img.save(filepath, "PNG")
