import json
import tempfile
import unittest
from pathlib import Path

from interview_agent.question_bank.repository import load_question_bank, query_questions


class QuestionBankTests(unittest.TestCase):
    def tearDown(self):
        load_question_bank.cache_clear()

    def test_normalized_keyword_matches(self):
        self.assertEqual(query_questions(keyword="Java Script")[0].id, "frontend-js-001")

    def test_excludes_asked_question(self):
        results = query_questions(category="后端", excluded_ids={"backend-redis-001"})
        self.assertTrue(results)
        self.assertNotEqual(results[0].id, "backend-redis-001")

    def test_limit_is_bounded(self):
        self.assertLessEqual(len(query_questions(limit=100)), 20)

    def test_duplicate_id_is_rejected(self):
        item = {
            "id": "same", "category": "后端", "difficulty": "初级", "tags": [],
            "question": "q", "focus": "f", "reference_points": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bank.json"
            path.write_text(json.dumps([item, item], ensure_ascii=False), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "重复"):
                load_question_bank(str(path))


if __name__ == "__main__":
    unittest.main()
