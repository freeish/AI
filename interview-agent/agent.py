"""
程序员面试模拟 Agent - 本地版本
使用标准 langchain + langgraph，不依赖平台 SDK
"""
import os
import json
from typing import Annotated

from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage
from langgraph.checkpoint.memory import MemorySaver

# 全局 checkpointer（必须在 build_agent 外部初始化，避免记忆丢失）
checkpointer = MemorySaver()

# 保留最近 30 轮对话 (60 条消息)
MAX_MESSAGES = 60


def _windowed_messages(old, new):
    """滑动窗口: 只保留最近 MAX_MESSAGES 条消息"""
    return add_messages(old, new)[-MAX_MESSAGES:]  # type: ignore


class AgentState(MessagesState):
    messages: Annotated[list[AnyMessage], _windowed_messages]


@tool
def query_question_bank(
    keyword: str = "",
    category: str = "",
    difficulty: str = "",
    limit: int = 3,
) -> str:
    """查询本地程序员面试题库。

    当需要根据候选人的技术栈选择面试题时调用。可以传入关键词（如 Redis、React）、
    分类（如 后端、前端、数据库、系统设计）和难度（初级、中级、高级）；条件可以留空。
    返回匹配题目的问题、考察点和参考要点。不要向候选人直接泄露参考要点。
    """
    question_bank_path = os.path.join(
        os.path.dirname(__file__), "question_bank.json"
    )
    with open(question_bank_path, "r", encoding="utf-8") as f:
        questions = json.load(f)

    normalized_keyword = keyword.strip().lower()
    normalized_category = category.strip().lower()
    normalized_difficulty = difficulty.strip().lower()

    matches = []
    for question in questions:
        searchable_text = " ".join(
            [
                question.get("question", ""),
                question.get("category", ""),
                question.get("difficulty", ""),
                " ".join(question.get("tags", [])),
            ]
        ).lower()

        if normalized_keyword and normalized_keyword not in searchable_text:
            continue
        if (
            normalized_category
            and normalized_category != question.get("category", "").lower()
        ):
            continue
        if (
            normalized_difficulty
            and normalized_difficulty != question.get("difficulty", "").lower()
        ):
            continue
        matches.append(question)

    safe_limit = max(1, min(limit, 5))
    matches = matches[:safe_limit]
    if not matches:
        return "题库中没有找到符合条件的题目，请放宽关键词、分类或难度条件。"

    return json.dumps(matches, ensure_ascii=False, indent=2)


def build_agent():
    """构建面试 Agent"""
    config_path = os.path.join(os.path.dirname(__file__), "config.json")

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    model_config = cfg["config"]
    system_prompt = cfg.get("sp", "") + """

# 题库工具使用规则
- 在选择新的技术题或切换考察方向前，优先调用 query_question_bank 查询题库。
- 根据候选人的技术栈和当前表现选择合适的分类、关键词与难度。
- 每次只向候选人提出一道题，可以自然改写题目，但不要一次展示多道候选题。
- 工具返回的 reference_points 只用于判断回答和设计追问，不得直接展示给候选人。
- 如果题库没有匹配结果，可以放宽查询条件再次查询；仍无结果时才自行设计题目。
"""

    llm = ChatOpenAI(
        model=model_config["model"],
        api_key=model_config["api_key"],
        base_url=model_config["base_url"],
        temperature=model_config.get("temperature", 0.7),
        streaming=True,
        timeout=model_config.get("timeout", 600),
        max_tokens=model_config.get("max_completion_tokens", 10000),
    )

    return create_agent(
        model=llm,
        system_prompt=system_prompt,
        tools=[query_question_bank],
        checkpointer=checkpointer,
        state_schema=AgentState,
    )
