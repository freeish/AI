import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from interview_agent.knowledge_base import sync_knowledge
from interview_agent.llm.tools import (
    ToolRoutingState,
    create_local_knowledge_tool,
    create_question_tool,
    create_trending_questions_tool,
)


class ToolRoutingTests(unittest.TestCase):
    def test_local_question_bank_requires_web_attempt_first(self):
        state = ToolRoutingState()
        local_tool = create_question_tool((), state)

        result = json.loads(local_tool.invoke({"keyword": "Java"}))

        self.assertEqual(result["status"], "source_required")

    @patch(
        "interview_agent.llm.tools.trending_questions."
        "DdgsSearchClient.trending_interview_questions"
    )
    def test_web_success_prevents_local_fallback(self, search):
        search.return_value = {
            "search_id": "web-java",
            "results": [
                {"title": "Java interview questions", "url": "https://a.example"},
                {"title": "Backend interview guide", "url": "https://b.example"},
            ],
        }
        state = ToolRoutingState()
        web_tool = create_trending_questions_tool(state)
        local_tool = create_question_tool((), state)

        web_tool.invoke({"technology": "Java"})
        result = json.loads(local_tool.invoke({"keyword": "Java"}))

        self.assertIn("web", state.succeeded)
        self.assertEqual(result["status"], "previous_source_succeeded")

    @patch(
        "interview_agent.llm.tools.trending_questions."
        "DdgsSearchClient.trending_interview_questions"
    )
    def test_insufficient_web_results_enable_local_fallback(self, search):
        search.return_value = {
            "search_id": "web-java",
            "results": [],
        }
        state = ToolRoutingState()
        web_tool = create_trending_questions_tool(state)
        local_tool = create_question_tool((), state)

        web_result = json.loads(web_tool.invoke({"technology": "Java"}))
        state.attempted.add("local")
        local_result = json.loads(local_tool.invoke({"keyword": "Java"}))

        self.assertEqual(web_result["status"], "insufficient_results")
        self.assertNotIn("web", state.succeeded)
        self.assertIn("question", local_result)

    def test_local_priority_blocks_web_until_local_attempted(self):
        state = ToolRoutingState("local")
        web_tool = create_trending_questions_tool(state)

        result = json.loads(web_tool.invoke({"technology": "Java"}))

        self.assertEqual(result["status"], "source_required")

    def test_local_success_blocks_later_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "knowledge.db"
            knowledge = Path(directory) / "docs"
            knowledge.mkdir()
            (knowledge / "java.md").write_text("Java 并发线程池容量设计", encoding="utf-8")
            sync_knowledge(knowledge, database)
            state = ToolRoutingState("local")
            local_tool = create_local_knowledge_tool(database, state)
            question_tool = create_question_tool((), state)

            local_result = json.loads(local_tool.invoke({"query": "Java"}))
            fallback_result = json.loads(question_tool.invoke({"keyword": "Java"}))

            self.assertTrue(local_result["results"])
            self.assertEqual(fallback_result["status"], "previous_source_succeeded")


if __name__ == "__main__":
    unittest.main()
