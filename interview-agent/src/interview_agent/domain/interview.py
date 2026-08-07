"""面试会话领域模型与阶段规则。"""

from dataclasses import dataclass, field


STAGES = (
    (0, "项目经验深挖"),
    (2, "基础知识考察"),
    (4, "系统设计"),
    (5, "编码与边界条件"),
)


@dataclass
class InterviewSession:
    id: str
    candidate_profile: str = ""
    answer_count: int = 0
    max_answers: int = 6
    asked_question_ids: list[str] = field(default_factory=list)
    current_question_id: str | None = None
    status: str = "active"

    @property
    def stage(self) -> str:
        stage = STAGES[0][1]
        for threshold, name in STAGES:
            if self.answer_count >= threshold:
                stage = name
        return stage
