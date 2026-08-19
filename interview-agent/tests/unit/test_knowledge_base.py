import tempfile
import unittest
from pathlib import Path

from interview_agent.knowledge_base import search_knowledge, sync_knowledge


class KnowledgeBaseTests(unittest.TestCase):
    def test_sync_and_search_markdown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            knowledge = root / "knowledge"
            knowledge.mkdir()
            (knowledge / "java.md").write_text(
                "# Java 并发\n\nConcurrentHashMap 使用 CAS 和 synchronized。",
                encoding="utf-8",
            )
            database = root / "knowledge.db"

            self.assertEqual(sync_knowledge(knowledge, database), 1)
            results = search_knowledge(database, "ConcurrentHashMap")
            chinese_results = search_knowledge(database, "并发")

            self.assertEqual(results[0]["source"], "java.md")
            self.assertIn("synchronized", results[0]["content"])
            self.assertEqual(chinese_results[0]["source"], "java.md")


if __name__ == "__main__":
    unittest.main()
