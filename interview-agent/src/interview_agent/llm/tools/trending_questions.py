"""热门面试题联网搜索的 LangChain Tool 适配器。"""

import json
from typing import Literal

from langchain_core.tools import tool

from interview_agent.integrations.web_search import DdgsSearchClient, WebSearchError
from interview_agent.llm.tools.router import ToolRoutingState


def create_trending_questions_tool(routing_state: ToolRoutingState):
    client = DdgsSearchClient()

    @tool("search_trending_interview_questions")
    def search_trending_interview_questions(
        technology: str,
        role: str = "软件工程师",
        time_range: Literal["week", "month", "year"] = "year",
    ) -> str:
        """联网查询近期热门或高频技术面试题来源。

        适用于候选人要求热门题、题库缺少相关技术，或需要了解当前面试趋势时。
        结果是外部来源摘要而非权威答案；提出问题前至少比较两个来源。
        """
        blocked = routing_state.blocked("web")
        if blocked:
            return json.dumps(blocked, ensure_ascii=False)
        routing_state.attempted.add("web")
        try:
            result = client.trending_interview_questions(
                technology=technology,
                role=role,
                time_range=time_range,
                max_results=5,
            )
            if len(result.get("results", [])) < 2:
                result["status"] = "insufficient_results"
                result["message"] = "有效来源不足两个，请回退本地题库"
                return json.dumps(result, ensure_ascii=False)
            routing_state.succeeded.add("web")
            return json.dumps(result, ensure_ascii=False)
        except WebSearchError as exc:
            return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)

    return search_trending_interview_questions
