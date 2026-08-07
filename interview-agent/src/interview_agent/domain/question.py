"""面试题领域模型。"""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Question:
    id: str
    category: str
    difficulty: str
    tags: tuple[str, ...]
    question: str
    focus: str
    reference_points: tuple[str, ...]

    def to_dict(self) -> dict:
        value = asdict(self)
        value["tags"] = list(self.tags)
        value["reference_points"] = list(self.reference_points)
        return value
