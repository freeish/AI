"""编排面试用例，不处理命令行输入。"""

from pathlib import Path

from langchain_openai import ChatOpenAI

from interview_agent.domain.interview import InterviewSession
from interview_agent.llm.evaluator import evaluate_answer, evaluate_dynamic_answer
from interview_agent.llm.interviewer import build_interviewer, stream_interviewer
from interview_agent.llm.prompts import AgentContext
from interview_agent.persistence.sqlite_store import InterviewStore
from interview_agent.question_bank.repository import get_question


class InterviewService:
    def __init__(
        self,
        store: InterviewStore,
        model: ChatOpenAI,
        system_prompt: str,
        knowledge_database: Path,
        knowledge_priority: str,
    ):
        self.store = store
        self.model = model
        self.system_prompt = system_prompt
        self.knowledge_database = knowledge_database
        self.knowledge_priority = knowledge_priority

    def evaluate_current_answer(
        self, session: InterviewSession, answer: str, *, skipped: bool = False
    ) -> None:
        if skipped or not session.current_question_id:
            return
        question = get_question(session.current_question_id)
        if question:
            self.store.add_evaluation(
                session.id, evaluate_answer(self.model, question, answer)
            )
        else:
            question_text = self.store.last_assistant_message(session.id)
            if question_text:
                self.store.add_evaluation(
                    session.id,
                    evaluate_dynamic_answer(
                        self.model,
                        question_id=session.current_question_id,
                        question_text=question_text,
                        answer=answer,
                    ),
                )

    def ask_next(self, session: InterviewSession) -> str:
        context = AgentContext(
            stage=session.stage,
            asked_question_ids=tuple(session.asked_question_ids),
            answer_count=session.answer_count,
            max_answers=session.max_answers,
        )
        interviewer = build_interviewer(
            self.model,
            self.system_prompt,
            context,
            self.knowledge_database,
            self.knowledge_priority,
        )
        response, selected_ids = stream_interviewer(
            interviewer, self.store.recent_messages(session.id)
        )
        if not response:
            raise RuntimeError("未获取到模型回复")
        self.store.add_message(session.id, "assistant", response)
        if selected_ids:
            selected = selected_ids[-1]
            if selected not in session.asked_question_ids:
                session.asked_question_ids.append(selected)
            session.current_question_id = selected
        self.store.save_session(session)
        return response
