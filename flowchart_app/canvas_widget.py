"""مساحة الرسم التفاعلية (QGraphicsView) مفوضة لخدمات HistoryStack و FlowRepository و PngReportExporter."""

import copy
import uuid
from typing import Optional

from PyQt5.QtCore import QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QGraphicsPathItem, QGraphicsScene, QGraphicsView

from .domain.expressions import next_comparator, next_operator
from .graphics_items import ConnectionItem, FlowNodeItem, RunnerDotItem, get_node_size
from .services.flow_repository import FlowRepository
from .services.history import HistoryStack
from .services.png_exporter import PngReportExporter
from .styles import get_theme_palette


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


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
        self.repository = FlowRepository(settings_manager.data_dir)
        self.history = HistoryStack(max_size=50)
        self.png_exporter = PngReportExporter()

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

        self.node_items: dict[str, FlowNodeItem] = {}
        self.conn_items: dict[str, ConnectionItem] = {}
        self.runner_dot = RunnerDotItem()
        self.scene.addItem(self.runner_dot)

        self.zoom_scale = 1.0
        self._dragging_arrow = None
        self.scene.selectionChanged.connect(self._on_scene_selection_changed)

    @property
    def autosave_file(self):
        return self.repository.autosave_file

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
        temp_item.setPen(QPen(QColor("#2563eb"), 3.0, Qt.DashLine, Qt.RoundCap))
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
    def _create_node_item(self, node_id: str, node_type: str, x: float, y: float, data: dict) -> FlowNodeItem:
        item = FlowNodeItem(
            node_id=node_id,
            node_type=node_type,
            x=x,
            y=y,
            data=data,
            settings_provider=lambda: self.settings_manager.settings,
            format_num_fn=self.settings_manager.format_num,
        )
        item.positionMoving.connect(self.update_connections_for_node)
        item.positionCommitted.connect(lambda _nid: self.save_history_state())
        item.editRequested.connect(self.nodeEditRequested.emit)
        item.operatorCycleRequested.connect(self.cycle_node_operator)
        item.deleteRequested.connect(self.delete_node)
        item.portDragStarted.connect(self.start_arrow_drag)
        self.scene.addItem(item)
        self.node_items[node_id] = item
        return item

    def _create_connection_item(self, conn_id: str, from_id: str, from_port: str, to_id: str):
        fn = self.node_items.get(from_id)
        tn = self.node_items.get(to_id)
        if not fn or not tn:
            return
        item = ConnectionItem(
            conn_id=conn_id,
            from_node=fn,
            from_port=from_port,
            to_node=tn,
            theme_provider=lambda: self.settings_manager.settings.get("theme", "light"),
            on_delete=self.delete_connection,
        )
        self.scene.addItem(item)
        self.conn_items[conn_id] = item

    def _try_auto_connect(self, from_node: FlowNodeItem, to_node_id: str):
        if from_node.node_type == "end":
            return
        port = "yes" if from_node.node_type == "decision" else "out"
        exists = any(
            c.from_node.node_id == from_node.node_id and c.from_port in ("out", "yes")
            for c in self.conn_items.values()
        )
        if not exists:
            self._create_connection_item(_new_id("conn"), from_node.node_id, port, to_node_id)

    def add_shape_auto(self, shape_type: str):
        selected = [it for it in self.scene.selectedItems() if isinstance(it, FlowNodeItem)]
        ref_node = selected[0] if selected else (list(self.node_items.values())[-1] if self.node_items else None)
        nx, ny = (ref_node.x(), ref_node.y() + ref_node.h + 36) if ref_node else (290, 40)
        self.add_new_shape(shape_type, nx, ny, auto_from=ref_node)

    def add_new_shape(self, shape_type: str, x: float, y: float, auto_from: Optional[FlowNodeItem] = None):
        if shape_type == "start":
            for n in self.node_items.values():
                if n.node_type == "start":
                    self.select_node(n.node_id)
                    self.toastRequested.emit("يوجد شكل (بداية) بالفعل في المخطط! تم تحديده لك.", "info")
                    return

        x, y = max(20.0, x), max(20.0, y)
        if self.settings_manager.settings.get("gridMode") == "both":
            x = round(x / 12.0) * 12.0
            y = round(y / 12.0) * 12.0

        node_id = _new_id("node")
        node = self._create_node_item(node_id, shape_type, x, y, get_default_node_data(shape_type))

        if auto_from is not None and shape_type != "start":
            self._try_auto_connect(auto_from, node_id)
        elif shape_type != "start":
            for cand in self.node_items.values():
                if (
                    cand.node_id != node_id
                    and cand.node_type != "end"
                    and abs(cand.x() - node.x()) < 90
                    and node.y() > cand.y()
                    and node.y() - cand.y() < 190
                ):
                    self._try_auto_connect(cand, node_id)
                    break

        self.select_node(node_id)
        self.save_history_state()
        self.settings_manager.play_sound("pop")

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
        self._create_connection_item(_new_id("conn"), from_id, from_port, to_id)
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
            node.data["operator"] = next_operator(node.data.get("operator", "+"))
            changed = True
        elif node.node_type == "decision":
            node.data["comparator"] = next_comparator(node.data.get("comparator", ">"))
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
        return {
            "nodes": [
                {
                    "id": n.node_id,
                    "type": n.node_type,
                    "x": n.x(),
                    "y": n.y(),
                    "data": copy.deepcopy(n.data),
                }
                for n in self.node_items.values()
            ],
            "connections": [
                {
                    "id": c.conn_id,
                    "from": c.from_node.node_id,
                    "fromPort": c.from_port,
                    "to": c.to_node.node_id,
                }
                for c in self.conn_items.values()
            ],
        }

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
            self._create_node_item(
                n["id"],
                n["type"],
                float(n.get("x", 290)),
                float(n.get("y", 40)),
                copy.deepcopy(n.get("data", {})),
            )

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
        graph = self.export_graph_data()
        if not self.history.push(graph):
            return
        self._emit_history_flags()
        self.repository.save_autosave(graph)
        self.graphChanged.emit()

    def _emit_history_flags(self):
        self.historyStateChanged.emit(self.history.can_undo, self.history.can_redo)

    def undo(self):
        state = self.history.undo()
        if state is None:
            return
        self.load_graph_data(state, push_history=False)
        self._emit_history_flags()

    def redo(self):
        state = self.history.redo()
        if state is None:
            return
        self.load_graph_data(state, push_history=False)
        self._emit_history_flags()

    def load_autosave_if_exists(self) -> bool:
        data = self.repository.load_autosave()
        if data:
            self.load_graph_data(data, push_history=True)
            return True
        return False

    # ===== حفظ وفتح ملفات .flow =====
    def save_flow_file(self, filepath: str):
        self.repository.save_flow(filepath, self.export_graph_data(), self.settings_manager.student_info)

    def open_flow_file(self, filepath: str):
        graph_data, student_info = self.repository.load_flow(filepath)
        if student_info is not None:
            self.settings_manager.set_student_info(student_info)
        self.load_graph_data(graph_data, push_history=True)

    # ===== تصدير صورة PNG عالية الدقة =====
    def export_png(self, filepath: str, exec_state: dict) -> bool:
        if not self.node_items:
            return False

        def _render_scene(painter: QPainter, target_rect: QRectF):
            items_rect = self.scene.itemsBoundingRect().adjusted(-20, -20, 20, 20)
            self.scene.clearSelection()
            was_dot = self.runner_dot.isVisible()
            self.runner_dot.setVisible(False)
            self.scene.render(painter, target_rect, items_rect, Qt.KeepAspectRatio)
            self.runner_dot.setVisible(was_dot)

        return self.png_exporter.export(
            filepath=filepath,
            scene_render_fn=_render_scene,
            settings=self.settings_manager.settings,
            student_info=self.settings_manager.student_info,
            exec_state=exec_state,
            fmt_fn=self.settings_manager.format_num,
        )
