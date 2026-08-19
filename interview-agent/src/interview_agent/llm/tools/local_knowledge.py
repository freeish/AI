"""本地知识库 LangChain Tool。"""

import hashlib
import json
import sqlite3
from pathlib import Path

from langchain_core.tools import tool

from interview_agent.knowledge_base import search_knowledge
from interview_agent.llm.tools.router import ToolRoutingState


def create_local_knowledge_tool(database: Path, routing_state: ToolRoutingState):
    @tool("search_local_knowledge")
    def search_local_knowledge(query: str) -> str:
        """检索本地技术资料，返回可用于生成面试题的原文片段和来源。"""
        blocked = routing_state.blocked("local")
        if blocked:
            return json.dumps(blocked, ensure_ascii=False)
        routing_state.attempted.add("local")
        try:
            results = search_knowledge(database, query)
        except (OSError, sqlite3.Error) as exc:
            return json.dumps(
                {"status": "error", "message": f"本地知识库查询失败：{exc}"},
                ensure_ascii=False,
            )
        if not results:
            return json.dumps(
                {"status": "not_found", "message": "本地知识库没有匹配内容"},
                ensure_ascii=False,
            )
        routing_state.succeeded.add("local")
        search_id = "knowledge-" + hashlib.sha256(query.encode()).hexdigest()[:12]
        return json.dumps(
            {"search_id": search_id, "results": results}, ensure_ascii=False
        )

    return search_local_knowledge
