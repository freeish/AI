"""面试官 Agent 构建和流式输出。"""

import json
from typing import Any

from langchain.agents import create_agent
from langchain_core.messages import AIMessageChunk, ToolMessage
from langchain_openai import ChatOpenAI

from interview_agent.llm.prompts import AgentContext, interviewer_prompt
from interview_agent.llm.tools import (
    ToolRoutingState,
    create_question_tool,
    create_trending_questions_tool,
)


def build_interviewer(
    model: ChatOpenAI,
    base_prompt: str,
    context: AgentContext,
):
    routing_state = ToolRoutingState()
    tools = [create_trending_questions_tool(routing_state)]
    tools.append(create_question_tool(context.asked_question_ids, routing_state))
    return create_agent(
        model=model,
        system_prompt=interviewer_prompt(base_prompt, context),
        tools=tools,
    )


def _text_from_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        )
    return str(content or "")


def stream_interviewer(agent, messages: list[dict[str, str]]) -> tuple[str, list[str]]:
    chunks: list[str] = []
    question_ids: list[str] = []
    while messages and messages[0]["role"] == "assistant":
        messages = messages[1:]

    for message, _metadata in agent.stream(
        {"messages": messages}, stream_mode="messages"
    ):
        if isinstance(message, ToolMessage):
            try:
                payload = json.loads(_text_from_content(message.content))
                question_id = (
                    payload.get("id") or payload.get("search_id")
                    if isinstance(payload, dict)
                    else None
                )
                if question_id:
                    question_ids.append(question_id)
            except (json.JSONDecodeError, TypeError):
                pass
            continue
        if isinstance(message, AIMessageChunk) and not message.tool_call_chunks:
            text = _text_from_content(message.content)
            if text:
                print(text, end="", flush=True)
                chunks.append(text)
    return "".join(chunks).strip(), list(dict.fromkeys(question_ids))
