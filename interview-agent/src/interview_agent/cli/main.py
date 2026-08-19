"""交互式程序员面试命令行。"""

from __future__ import annotations

import argparse
import json
import sqlite3

from interview_agent.config import ConfigurationError, load_settings
from interview_agent.domain.report import build_report
from interview_agent.llm.client import create_model
from interview_agent.knowledge_base import sync_knowledge
from interview_agent.persistence.sqlite_store import InterviewStore
from interview_agent.question_bank.repository import load_question_bank
from interview_agent.services.interview_service import InterviewService
from interview_agent.text import normalize_unicode


END_COMMANDS = {"结束面试", "提前评价", "/end", "/report"}
QUIT_COMMANDS = {"quit", "exit", "q", "/quit"}
SKIP_COMMANDS = {"跳过", "/skip"}


def friendly_error(exc: Exception) -> str:
    text = str(exc).lower()
    if "401" in text or "authentication" in text or "api key" in text:
        return "模型认证失败，请检查 DEEPSEEK_API_KEY。"
    if "429" in text or "rate limit" in text:
        return "模型服务限流，请稍后重试。"
    if "timeout" in text or "timed out" in text:
        return "模型请求超时，请检查网络后重试。"
    if isinstance(exc, (json.JSONDecodeError, ValueError)):
        return f"数据格式错误：{exc}"
    return f"调用失败：{exc}"


def parse_arguments(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description="程序员模拟面试 Agent")
    parser.add_argument("--resume", metavar="SESSION_ID", help="恢复未完成的面试")
    parser.add_argument("--list", action="store_true", help="列出最近的面试会话")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_arguments(argv)
    try:
        settings = load_settings(require_api_key=not args.list)
        load_question_bank()
        sync_knowledge(settings.knowledge_directory, settings.knowledge_database_path)
    except (ConfigurationError, ValueError, sqlite3.Error) as exc:
        print(f"❌ 启动失败：{exc}")
        return 2

    store = InterviewStore(settings.database_path)
    if args.list:
        sessions = store.list_sessions()
        print("暂无已保存会话。" if not sessions else "")
        for item in sessions:
            print(
                f"{item['id']}  {item['status']}  "
                f"{item['answer_count']}/{item['max_answers']}  {item['updated_at']}"
            )
        store.close()
        return 0

    if args.resume:
        session = store.get_session(args.resume)
        if not session:
            print(f"❌ 找不到会话：{args.resume}")
            store.close()
            return 2
        if session.status != "active":
            print("该面试已完成，以下是已有报告：\n")
            print(build_report(session, store.evaluations(session.id)))
            store.close()
            return 0
    else:
        session = store.create_session(settings.max_answers)

    model = create_model(settings)
    service = InterviewService(
        store,
        model,
        settings.system_prompt,
        settings.knowledge_database_path,
        settings.knowledge_priority,
    )
    print("=" * 60)
    print("  🎯 程序员面试模拟 Agent")
    print(f"  会话 ID：{session.id}")
    print("  命令：结束面试 / 跳过 / quit")
    print("=" * 60)
    print(
        f"\n已恢复会话，当前阶段：{session.stage}"
        if session.candidate_profile
        else "\n📝 请先输入工作年限、技术栈、项目经历和期望方向。"
    )

    try:
        while session.status == "active":
            try:
                user_input = normalize_unicode(input("\n🧑 候选人: ")).strip()
            except (EOFError, KeyboardInterrupt):
                print("\n")
                user_input = "quit"
            if not user_input:
                continue
            normalized = user_input.casefold()
            if normalized in QUIT_COMMANDS:
                print(f"面试已保存。恢复命令：interview-agent --resume {session.id}")
                break
            if user_input in END_COMMANDS or normalized in END_COMMANDS:
                session.status = "completed"
                store.save_session(session)
                print("\n" + build_report(session, store.evaluations(session.id)))
                break

            store.add_message(session.id, "user", user_input)
            if not session.candidate_profile:
                session.candidate_profile = user_input
            else:
                try:
                    service.evaluate_current_answer(
                        session, user_input, skipped=user_input in SKIP_COMMANDS
                    )
                except Exception as exc:
                    print(f"\n⚠️ 本题评分暂未保存：{friendly_error(exc)}")
                session.answer_count += 1
                if session.answer_count >= session.max_answers:
                    session.status = "completed"
                    store.save_session(session)
                    print("\n" + build_report(session, store.evaluations(session.id)))
                    break

            store.save_session(session)
            try:
                print("\n🎤 面试官: ", end="", flush=True)
                service.ask_next(session)
                print()
            except Exception as exc:
                print(f"\n❌ {friendly_error(exc)}")
                print("当前会话已保存，可以检查配置后重试。")
                break
    finally:
        store.close()
    return 0
