"""题库加载、校验和查询。"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Iterable

from interview_agent.question_bank.models import Question


VALID_DIFFICULTIES = {"初级", "中级", "高级"}


def _normalize(value: str) -> str:
    return re.sub(r"[\s_\-./]+", "", value.casefold())


@lru_cache(maxsize=4)
def load_question_bank(path: str | None = None) -> tuple[Question, ...]:
    bank_path = Path(path) if path else files(__package__).joinpath("questions.json")
    try:
        raw = json.loads(bank_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取题库 {bank_path}: {exc}") from exc
    if not isinstance(raw, list):
        raise ValueError("题库根节点必须是数组")

    questions: list[Question] = []
    seen_ids: set[str] = set()
    required = {
        "id", "category", "difficulty", "tags", "question", "focus", "reference_points"
    }
    for index, item in enumerate(raw):
        if not isinstance(item, dict) or not required.issubset(item):
            raise ValueError(f"题库第 {index + 1} 项缺少必填字段")
        question_id = str(item["id"]).strip()
        if not question_id or question_id in seen_ids:
            raise ValueError(f"题目 ID 为空或重复: {question_id!r}")
        if item["difficulty"] not in VALID_DIFFICULTIES:
            raise ValueError(f"题目 {question_id} 的难度无效")
        if not isinstance(item["tags"], list) or not isinstance(
            item["reference_points"], list
        ):
            raise ValueError(f"题目 {question_id} 的 tags/reference_points 必须是数组")
        seen_ids.add(question_id)
        questions.append(
            Question(
                id=question_id,
                category=str(item["category"]).strip(),
                difficulty=str(item["difficulty"]).strip(),
                tags=tuple(str(value).strip() for value in item["tags"]),
                question=str(item["question"]).strip(),
                focus=str(item["focus"]).strip(),
                reference_points=tuple(
                    str(value).strip() for value in item["reference_points"]
                ),
            )
        )
    return tuple(questions)


def get_question(question_id: str) -> Question | None:
    return next((question for question in load_question_bank() if question.id == question_id), None)


def query_questions(
    keyword: str = "",
    category: str = "",
    difficulty: str = "",
    excluded_ids: Iterable[str] = (),
    limit: int = 3,
) -> list[Question]:
    excluded = set(excluded_ids)
    keywords = [_normalize(part) for part in re.split(r"[,，\s]+", keyword) if part]
    wanted_category = _normalize(category)
    wanted_difficulty = _normalize(difficulty)
    scored: list[tuple[int, int, Question]] = []

    for index, question in enumerate(load_question_bank()):
        if question.id in excluded:
            continue
        if wanted_category and wanted_category not in _normalize(question.category):
            continue
        if wanted_difficulty and wanted_difficulty != _normalize(question.difficulty):
            continue
        searchable = _normalize(
            " ".join(
                [question.question, question.category, question.difficulty, *question.tags]
            )
        )
        if keywords and not all(word in searchable for word in keywords):
            continue
        tag_text = {_normalize(tag) for tag in question.tags}
        score = sum(3 if word in tag_text else 1 for word in keywords)
        scored.append((score, -index, question))

    scored.sort(reverse=True, key=lambda item: (item[0], item[1]))
    return [item[2] for item in scored[: max(1, min(int(limit), 20))]]
