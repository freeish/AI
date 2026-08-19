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
        if routing_state.succeeded:
            return json.dumps(
                {
                    "status": "previous_source_succeeded",
                    "message": "更高优先级来源已成功，不应查询本地题库",
                },
                ensure_ascii=False,
            )
        missing = next(
            (source for source in routing_state.order if source not in routing_state.attempted),
            None,
        )
        if missing:
            return json.dumps(
                {
                    "status": "source_required",
                    "message": f"必须先调用 {missing} 来源",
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
