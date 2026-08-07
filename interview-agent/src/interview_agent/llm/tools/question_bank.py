"""本地题库的 LangChain Tool 适配器。"""

import json
from collections.abc import Iterable

from langchain_core.tools import tool

from interview_agent.llm.tools.router import ToolRoutingState
from interview_agent.question_bank.repository import query_questions


def create_question_tool(
    excluded_ids: Iterable[str], routing_state: ToolRoutingState
):
    excluded = set(excluded_ids)

    @tool("query_question_bank")
    def query_question_bank(
        keyword: str = "", category: str = "", difficulty: str = ""
    ) -> str:
        """查询本地程序员面试题库，每次返回一道尚未问过的题。

        返回内容包含内部评分参考，但不得向候选人展示。
        """
        if not routing_state.web_attempted:
            return json.dumps(
                {
                    "status": "web_search_required",
                    "message": "必须先调用 search_trending_interview_questions",
                },
                ensure_ascii=False,
            )
        if routing_state.web_succeeded:
            return json.dumps(
                {
                    "status": "web_search_succeeded",
                    "message": "联网搜索已有足够来源，不应再查询本地题库",
                },
                ensure_ascii=False,
            )
        matches = query_questions(
            keyword=keyword,
            category=category,
            difficulty=difficulty,
            excluded_ids=excluded,
            limit=1,
        )
        if not matches:
            return json.dumps(
                {"status": "not_found", "message": "没有匹配题目，请放宽条件"},
                ensure_ascii=False,
            )
        return json.dumps(matches[0].to_dict(), ensure_ascii=False)

    return query_question_bank
