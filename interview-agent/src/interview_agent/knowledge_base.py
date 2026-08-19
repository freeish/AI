"""本地 Markdown/TXT 知识库索引与检索。"""

from __future__ import annotations

import hashlib
import re
import sqlite3
from contextlib import closing
from pathlib import Path


def _documents(directory: Path) -> list[Path]:
    return sorted(
        path
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.casefold() in {".md", ".txt"}
    )


def _chunks(text: str, size: int = 1200):
    for block in re.split(r"\n\s*\n", text):
        block = re.sub(r"^#{1,6}\s+.*(?:\n|$)", "", block.strip()).strip()
        for start in range(0, len(block), size):
            chunk = block[start : start + size].strip()
            if chunk:
                yield chunk


def sync_knowledge(directory: Path, database: Path) -> int:
    """内容变化时重建 FTS5 索引，返回片段数。"""
    paths = _documents(directory) if directory.exists() else []
    digest = hashlib.sha256()
    documents: list[tuple[str, str]] = []
    for path in paths:
        content = path.read_text(encoding="utf-8")
        source = path.relative_to(directory).as_posix()
        digest.update(source.encode())
        digest.update(content.encode())
        documents.append((source, content))

    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS knowledge_meta "
            "(id INTEGER PRIMARY KEY CHECK (id = 1), signature TEXT NOT NULL)"
        )
        connection.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_chunks "
            "USING fts5(source UNINDEXED, title, content, tokenize='trigram')"
        )
        signature = digest.hexdigest()
        current = connection.execute(
            "SELECT signature FROM knowledge_meta WHERE id = 1"
        ).fetchone()
        if current and current[0] == signature:
            return connection.execute(
                "SELECT count(*) FROM knowledge_chunks"
            ).fetchone()[0]

        connection.execute("DELETE FROM knowledge_chunks")
        count = 0
        for source, content in documents:
            title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
            title = title_match.group(1).strip() if title_match else Path(source).stem
            for chunk in _chunks(content):
                connection.execute(
                    "INSERT INTO knowledge_chunks(source, title, content) VALUES (?, ?, ?)",
                    (source, title, chunk),
                )
                count += 1
        connection.execute(
            "INSERT OR REPLACE INTO knowledge_meta(id, signature) VALUES (1, ?)",
            (signature,),
        )
        return count


def search_knowledge(database: Path, query: str, limit: int = 5) -> list[dict]:
    query = query.strip()
    if not query or not database.exists():
        return []
    limit = max(1, min(limit, 10))
    terms = [term for term in re.split(r"[,，\s]+", query) if term]
    with closing(sqlite3.connect(database)) as connection:
        if any(len(term) < 3 for term in terms):
            conditions = " OR ".join("(title LIKE ? OR content LIKE ?)" for _ in terms)
            values = [value for term in terms for value in (f"%{term}%",) * 2]
            rows = connection.execute(
                "SELECT source, title, content FROM knowledge_chunks "
                f"WHERE {conditions} LIMIT ?",
                (*values, limit),
            ).fetchall()
        else:
            escaped = [term.replace('"', '""') for term in terms]
            match = " OR ".join(f'"{term}"' for term in escaped)
            rows = connection.execute(
                "SELECT source, title, content FROM knowledge_chunks "
                "WHERE knowledge_chunks MATCH ? ORDER BY bm25(knowledge_chunks) LIMIT ?",
                (match, limit),
            ).fetchall()
    return [
        {"source": source, "title": title, "content": content}
        for source, title, content in rows
    ]
