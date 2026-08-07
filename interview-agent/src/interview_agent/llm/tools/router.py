"""单轮 Agent 内的 Tool 调用状态。"""

from dataclasses import dataclass


@dataclass
class ToolRoutingState:
    web_attempted: bool = False
    web_succeeded: bool = False
