"""面试会话状态、SQLite 持久化和报告生成。"""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path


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


class InterviewStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self._create_schema()

    def _create_schema(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                candidate_profile TEXT NOT NULL DEFAULT '',
                answer_count INTEGER NOT NULL DEFAULT 0,
                max_answers INTEGER NOT NULL,
                asked_question_ids TEXT NOT NULL DEFAULT '[]',
                current_question_id TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            );
            CREATE TABLE IF NOT EXISTS evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                question_id TEXT NOT NULL,
                category TEXT NOT NULL,
                score INTEGER NOT NULL CHECK(score BETWEEN 1 AND 5),
                evidence TEXT NOT NULL,
                strength TEXT NOT NULL,
                improvement TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            );
            """
        )
        self.connection.commit()

    def create_session(self, max_answers: int) -> InterviewSession:
        session = InterviewSession(id=str(uuid.uuid4()), max_answers=max_answers)
        now = datetime.now(UTC).isoformat()
        self.connection.execute(
            """INSERT INTO sessions
            (id, max_answers, created_at, updated_at) VALUES (?, ?, ?, ?)""",
            (session.id, max_answers, now, now),
        )
        self.connection.commit()
        return session

    def get_session(self, session_id: str) -> InterviewSession | None:
        row = self.connection.execute(
            """SELECT id, candidate_profile, answer_count, max_answers,
            asked_question_ids, current_question_id, status
            FROM sessions WHERE id=?""",
            (session_id,),
        ).fetchone()
        if not row:
            return None
        return InterviewSession(
            id=row["id"],
            candidate_profile=row["candidate_profile"],
            answer_count=row["answer_count"],
            max_answers=row["max_answers"],
            asked_question_ids=json.loads(row["asked_question_ids"]),
            current_question_id=row["current_question_id"],
            status=row["status"],
        )

    def list_sessions(self, limit: int = 10) -> list[dict]:
        rows = self.connection.execute(
            """SELECT id, status, answer_count, max_answers, updated_at
            FROM sessions ORDER BY updated_at DESC LIMIT ?""",
            (max(1, min(limit, 100)),),
        ).fetchall()
        return [dict(row) for row in rows]

    def save_session(self, session: InterviewSession) -> None:
        self.connection.execute(
            """UPDATE sessions SET candidate_profile=?, answer_count=?, max_answers=?,
            asked_question_ids=?, current_question_id=?, status=?, updated_at=? WHERE id=?""",
            (
                session.candidate_profile,
                session.answer_count,
                session.max_answers,
                json.dumps(session.asked_question_ids, ensure_ascii=False),
                session.current_question_id,
                session.status,
                datetime.now(UTC).isoformat(),
                session.id,
            ),
        )
        self.connection.commit()

    def add_message(self, session_id: str, role: str, content: str) -> None:
        self.connection.execute(
            "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, datetime.now(UTC).isoformat()),
        )
        self.connection.commit()

    def recent_messages(self, session_id: str, limit: int = 40) -> list[dict[str, str]]:
        rows = self.connection.execute(
            """SELECT role, content FROM (
                SELECT id, role, content FROM messages
                WHERE session_id=? ORDER BY id DESC LIMIT ?
            ) ORDER BY id""",
            (session_id, max(2, limit)),
        ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in rows]

    def add_evaluation(
        self,
        session_id: str,
        question_id: str,
        category: str,
        result: dict,
    ) -> None:
        self.connection.execute(
            """INSERT INTO evaluations
            (session_id, question_id, category, score, evidence, strength, improvement, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                session_id,
                question_id,
                category,
                result["score"],
                result["evidence"],
                result["strength"],
                result["improvement"],
                datetime.now(UTC).isoformat(),
            ),
        )
        self.connection.commit()

    def evaluations(self, session_id: str) -> list[dict]:
        rows = self.connection.execute(
            """SELECT question_id, category, score, evidence, strength, improvement
            FROM evaluations WHERE session_id=? ORDER BY id""",
            (session_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self.connection.close()


def build_report(session: InterviewSession, evaluations: list[dict]) -> str:
    """只根据已保存证据生成确定性报告，避免模型临场编造分数。"""
    if not evaluations:
        overall = 0.0
        recommendation = "信息不足"
    else:
        overall = sum(item["score"] for item in evaluations) / len(evaluations)
        if overall >= 4.5:
            recommendation = "强烈推荐"
        elif overall >= 3.5:
            recommendation = "推荐"
        elif overall >= 2.5:
            recommendation = "待定"
        else:
            recommendation = "不推荐"

    grouped: dict[str, list[int]] = {}
    for item in evaluations:
        grouped.setdefault(item["category"], []).append(item["score"])
    score_lines = [
        f"- {category}：{sum(scores) / len(scores):.1f}/5"
        for category, scores in grouped.items()
    ] or ["- 暂无有效评分"]
    strengths = [f"- {item['strength']}" for item in evaluations if item["strength"]]
    improvements = [f"- {item['improvement']}" for item in evaluations if item["improvement"]]
    evidence = [
        f"- `{item['question_id']}`（{item['score']}/5）：{item['evidence']}"
        for item in evaluations
    ]

    return "\n".join(
        [
            "# 📋 面试评价报告",
            "",
            "## 候选人概况",
            session.candidate_profile or "未提供",
            "",
            "## 各维度评分",
            *score_lines,
            "",
            "## 综合评价",
            f"- 总体评分：{overall:.1f}/5" if evaluations else "- 总体评分：信息不足",
            f"- 推荐等级：{recommendation}",
            f"- 有效回答：{len(evaluations)}/{session.max_answers}",
            "",
            "## 亮点",
            *(strengths or ["- 暂无充分证据"]),
            "",
            "## 待提升",
            *(improvements or ["- 暂无充分证据"]),
            "",
            "## 评分证据",
            *(evidence or ["- 暂无"]),
        ]
    )
