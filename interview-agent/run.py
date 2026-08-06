"""交互式程序员面试 Agent。运行：python3 run.py"""

from __future__ import annotations

import argparse
import json
import sys

from agent import AgentContext, build_agent, create_model, evaluate_answer, stream_interviewer
from config_loader import ConfigurationError, load_settings
from interview_store import InterviewSession, InterviewStore, build_report
from question_bank import get_question, load_question_bank


END_COMMANDS = {"结束面试", "提前评价", "/end", "/report"}
QUIT_COMMANDS = {"quit", "exit", "q", "/quit"}
SKIP_COMMANDS = {"跳过", "/skip"}


def _friendly_error(exc: Exception) -> str:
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


def _evaluate_current_answer(store, session, model, answer: str) -> None:
    if not session.current_question_id or answer in SKIP_COMMANDS:
        return
    question = get_question(session.current_question_id)
    if not question:
        return
    try:
        result = evaluate_answer(model, question, answer)
        store.add_evaluation(session.id, question.id, question.category, result)
    except Exception as exc:
        print(f"\n⚠️ 本题评分暂未保存：{_friendly_error(exc)}")


def _ask_next(store, session: InterviewSession, model, base_prompt: str) -> None:
    context = AgentContext(
        stage=session.stage,
        asked_question_ids=tuple(session.asked_question_ids),
        answer_count=session.answer_count,
        max_answers=session.max_answers,
    )
    interviewer = build_agent(model, base_prompt, context)
    print("\n🎤 面试官: ", end="", flush=True)
    response, selected_ids = stream_interviewer(
        interviewer, store.recent_messages(session.id)
    )
    print()
    if not response:
        raise RuntimeError("未获取到模型回复")
    store.add_message(session.id, "assistant", response)
    if selected_ids:
        selected = selected_ids[-1]
        if selected not in session.asked_question_ids:
            session.asked_question_ids.append(selected)
        session.current_question_id = selected
    store.save_session(session)


def _arguments():
    parser = argparse.ArgumentParser(description="程序员模拟面试 Agent")
    parser.add_argument("--resume", metavar="SESSION_ID", help="恢复未完成的面试")
    parser.add_argument("--list", action="store_true", help="列出最近的面试会话")
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    try:
        settings = load_settings(require_api_key=not args.list)
        load_question_bank()  # 启动时立即校验题库
    except (ConfigurationError, ValueError) as exc:
        print(f"❌ 启动失败：{exc}")
        return 2

    store = InterviewStore(settings.database_path)
    if args.list:
        sessions = store.list_sessions()
        if not sessions:
            print("暂无已保存会话。")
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

    print("=" * 60)
    print("  🎯 程序员面试模拟 Agent")
    print(f"  会话 ID：{session.id}")
    print("  命令：结束面试 / 跳过 / quit")
    print("=" * 60)
    if session.candidate_profile:
        print(f"\n已恢复会话，当前阶段：{session.stage}")
    else:
        print("\n📝 请先输入工作年限、技术栈、项目经历和期望方向。")

    try:
        while session.status == "active":
            try:
                user_input = input("\n🧑 候选人: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n")
                user_input = "quit"
            if not user_input:
                continue
            normalized = user_input.casefold()
            if normalized in QUIT_COMMANDS:
                print(f"面试已保存。恢复命令：python3 run.py --resume {session.id}")
                break
            if user_input in END_COMMANDS or normalized in END_COMMANDS:
                session.status = "completed"
                store.save_session(session)
                print("\n" + build_report(session, store.evaluations(session.id)))
                break

            if not session.candidate_profile:
                session.candidate_profile = user_input
                store.add_message(session.id, "user", user_input)
            else:
                store.add_message(session.id, "user", user_input)
                _evaluate_current_answer(store, session, model, user_input)
                session.answer_count += 1
                if session.answer_count >= session.max_answers:
                    session.status = "completed"
                    store.save_session(session)
                    print("\n" + build_report(session, store.evaluations(session.id)))
                    break

            store.save_session(session)
            try:
                _ask_next(store, session, model, settings.system_prompt)
            except Exception as exc:
                print(f"\n❌ {_friendly_error(exc)}")
                print("当前会话已保存，可以检查配置后重试。")
                break
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
