"""单轮 Agent 内的 Tool 调用状态。"""

from dataclasses import dataclass, field


@dataclass
class ToolRoutingState:
    priority: str = "web"
    attempted: set[str] = field(default_factory=set)
    succeeded: set[str] = field(default_factory=set)

    @property
    def order(self) -> tuple[str, str]:
        return ("web", "local") if self.priority == "web" else ("local", "web")

    def blocked(self, source: str) -> dict | None:
        if self.succeeded:
            return {"status": "source_succeeded", "message": "已有来源成功返回结果"}
        index = self.order.index(source)
        required = self.order[:index]
        missing = next((item for item in required if item not in self.attempted), None)
        if missing:
            return {"status": "source_required", "message": f"必须先调用 {missing} 来源"}
        return None
