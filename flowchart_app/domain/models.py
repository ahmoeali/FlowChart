"""نماذج البيانات المهيكلة (Dataclasses) للمخطط الانسيابي وحالة التنفيذ."""

import copy
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class FlowNode:
    id: str
    type: str
    x: float
    y: float
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "FlowNode":
        return cls(
            id=str(raw["id"]),
            type=str(raw["type"]),
            x=float(raw.get("x", 290.0)),
            y=float(raw.get("y", 40.0)),
            data=copy.deepcopy(raw.get("data") or {}),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "x": self.x,
            "y": self.y,
            "data": copy.deepcopy(self.data),
        }


@dataclass
class FlowConnection:
    id: str
    from_id: str
    from_port: str
    to_id: str

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "FlowConnection":
        return cls(
            id=str(raw["id"]),
            from_id=str(raw["from"]),
            from_port=str(raw.get("fromPort") or "out"),
            to_id=str(raw["to"]),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "from": self.from_id,
            "fromPort": self.from_port,
            "to": self.to_id,
        }


@dataclass
class FlowGraph:
    nodes: list[FlowNode] = field(default_factory=list)
    connections: list[FlowConnection] = field(default_factory=list)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "FlowGraph":
        return cls(
            nodes=[FlowNode.from_dict(n) for n in raw.get("nodes", [])],
            connections=[FlowConnection.from_dict(c) for c in raw.get("connections", [])],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "connections": [c.to_dict() for c in self.connections],
        }


@dataclass
class ExecutionSnapshot:
    status: str
    variables: dict[str, Any]
    operations_log: list[dict[str, Any]]
    results_log: list[dict[str, Any]]
    printed_lines: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "variables": dict(self.variables),
            "operations_log": list(self.operations_log),
            "results_log": list(self.results_log),
            "printed_lines": list(self.printed_lines),
        }


@dataclass
class ValidationResult:
    ok: bool
    start_node: Optional[dict[str, Any]] = None
    error_message: str = ""
    error_node_id: Optional[str] = None


@dataclass
class StepOutcome:
    """نتيجة انتقال أو وصول إلى عقدة أثناء التنفيذ (خالية من أي اعتماد على Qt)."""

    ok: bool = True
    keep_running: bool = True
    status: str = "running"
    status_emoji: str = ""
    status_text: str = ""
    status_mode: str = "running"
    highlight_node_id: Optional[str] = None
    highlight_badge: str = ""
    highlight_color_idx: int = 0
    error_node_id: Optional[str] = None
    sound_kind: Optional[str] = None
    toast_message: Optional[str] = None
    toast_kind: str = "info"
    monitor_dirty: bool = False
    chosen_connection: Optional[dict[str, Any]] = None
    target_node: Optional[dict[str, Any]] = None
    paused_by_cancel: bool = False
