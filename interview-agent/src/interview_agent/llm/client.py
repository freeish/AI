from langchain_openai import ChatOpenAI

from interview_agent.config import Settings


def create_model(settings: Settings) -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.model,
        api_key=settings.api_key,
        base_url=settings.base_url,
        temperature=settings.temperature,
        timeout=settings.timeout,
        max_tokens=settings.max_completion_tokens,
        max_retries=2,
        extra_body={"thinking": {"type": settings.thinking}},
    )
