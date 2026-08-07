"""逐题评分领域模型。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evaluation:
    question_id: str
    category: str
    score: int
    evidence: str
    strength: str
    improvement: str
