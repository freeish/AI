import tempfile
import unittest
from pathlib import Path

from interview_store import InterviewStore, build_report


class InterviewStoreTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.store = InterviewStore(Path(self.tempdir.name) / "test.db")

    def tearDown(self):
        self.store.close()
        self.tempdir.cleanup()

    def test_stage_progression(self):
        session = self.store.create_session(6)
        self.assertEqual(session.stage, "项目经验深挖")
        session.answer_count = 2
        self.assertEqual(session.stage, "基础知识考察")
        session.answer_count = 4
        self.assertEqual(session.stage, "系统设计")
        session.asked_question_ids = ["backend-redis-001"]
        self.store.save_session(session)
        restored = self.store.get_session(session.id)
        self.assertEqual(restored.asked_question_ids, ["backend-redis-001"])

    def test_messages_keep_only_visible_roles(self):
        session = self.store.create_session(6)
        self.store.add_message(session.id, "user", "hello")
        self.store.add_message(session.id, "assistant", "question")
        self.assertEqual(self.store.recent_messages(session.id), [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "question"},
        ])

    def test_report_uses_saved_evidence(self):
        session = self.store.create_session(6)
        session.candidate_profile = "后端工程师"
        self.store.add_evaluation(session.id, "backend-redis-001", "后端", {
            "score": 4, "evidence": "解释了三类缓存问题",
            "strength": "方案完整", "improvement": "补充容量评估",
        })
        report = build_report(session, self.store.evaluations(session.id))
        self.assertIn("总体评分：4.0/5", report)
        self.assertIn("解释了三类缓存问题", report)


if __name__ == "__main__":
    unittest.main()
