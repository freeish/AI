import json
from collections.abc import Iterable
from typing import Literal

from langchain_core.tools import tool

from interview_agent.question_bank.repository import query_questions
from interview_agent.tools.web_search import DdgsSearchClient, WebSearchError


def create_question_tool(excluded_ids: Iterable[str]):
    excluded = set(excluded_ids)

    @tool("query_question_bank")
    def query_question_bank(
        keyword: str = "", category: str = "", difficulty: str = ""
    ) -> str:
        """查询本地程序员面试题库，每次返回一道尚未问过的题。

        返回内容包含内部评分参考，但不得向候选人展示。
        """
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


def create_trending_questions_tool():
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
        try:
            result = client.trending_interview_questions(
                technology=technology,
                role=role,
                time_range=time_range,
                max_results=5,
            )
            return json.dumps(result, ensure_ascii=False)
        except WebSearchError as exc:
            return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)

    return search_trending_interview_questions
