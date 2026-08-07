"""SQLite 面试仓储。"""

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from interview_agent.domain.evaluation import Evaluation
from interview_agent.domain.interview import InterviewSession
from interview_agent.text import normalize_unicode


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
                id TEXT PRIMARY KEY, candidate_profile TEXT NOT NULL DEFAULT '',
                answer_count INTEGER NOT NULL DEFAULT 0, max_answers INTEGER NOT NULL,
                asked_question_ids TEXT NOT NULL DEFAULT '[]', current_question_id TEXT,
                status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL, created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            );
            CREATE TABLE IF NOT EXISTS evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL,
                question_id TEXT NOT NULL, category TEXT NOT NULL,
                score INTEGER NOT NULL CHECK(score BETWEEN 1 AND 5),
                evidence TEXT NOT NULL, strength TEXT NOT NULL,
                improvement TEXT NOT NULL, created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            );
            """
        )
        self.connection.commit()

    def create_session(self, max_answers: int) -> InterviewSession:
        session = InterviewSession(id=str(uuid.uuid4()), max_answers=max_answers)
        now = datetime.now(UTC).isoformat()
        self.connection.execute(
            "INSERT INTO sessions (id, max_answers, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (session.id, max_answers, now, now),
        )
        self.connection.commit()
        return session

    def get_session(self, session_id: str) -> InterviewSession | None:
        row = self.connection.execute(
            """SELECT id, candidate_profile, answer_count, max_answers,
            asked_question_ids, current_question_id, status FROM sessions WHERE id=?""",
            (session_id,),
        ).fetchone()
        if not row:
            return None
        return InterviewSession(
            id=row["id"], candidate_profile=row["candidate_profile"],
            answer_count=row["answer_count"], max_answers=row["max_answers"],
            asked_question_ids=json.loads(row["asked_question_ids"]),
            current_question_id=row["current_question_id"], status=row["status"],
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
            (normalize_unicode(session.candidate_profile), session.answer_count, session.max_answers,
             json.dumps(session.asked_question_ids, ensure_ascii=False),
             session.current_question_id, session.status, datetime.now(UTC).isoformat(), session.id),
        )
        self.connection.commit()

    def add_message(self, session_id: str, role: str, content: str) -> None:
        self.connection.execute(
            "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, normalize_unicode(content), datetime.now(UTC).isoformat()),
        )
        self.connection.commit()

    def recent_messages(self, session_id: str, limit: int = 40) -> list[dict[str, str]]:
        rows = self.connection.execute(
            """SELECT role, content FROM (
                SELECT id, role, content FROM messages WHERE session_id=?
                ORDER BY id DESC LIMIT ?
            ) ORDER BY id""",
            (session_id, max(2, limit)),
        ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in rows]

    def last_assistant_message(self, session_id: str) -> str | None:
        row = self.connection.execute(
            """SELECT content FROM messages WHERE session_id=? AND role='assistant'
            ORDER BY id DESC LIMIT 1""",
            (session_id,),
        ).fetchone()
        return str(row["content"]) if row else None

    def add_evaluation(self, session_id: str, evaluation: Evaluation) -> None:
        self.connection.execute(
            """INSERT INTO evaluations
            (session_id, question_id, category, score, evidence, strength, improvement, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (session_id, evaluation.question_id, normalize_unicode(evaluation.category), evaluation.score,
             normalize_unicode(evaluation.evidence), normalize_unicode(evaluation.strength),
             normalize_unicode(evaluation.improvement),
             datetime.now(UTC).isoformat()),
        )
        self.connection.commit()

    def evaluations(self, session_id: str) -> list[Evaluation]:
        rows = self.connection.execute(
            """SELECT question_id, category, score, evidence, strength, improvement
            FROM evaluations WHERE session_id=? ORDER BY id""",
            (session_id,),
        ).fetchall()
        return [Evaluation(**dict(row)) for row in rows]

    def close(self) -> None:
        self.connection.close()
