import json
import unittest
from unittest.mock import patch

from interview_agent.llm.tools import (
    ToolRoutingState,
    create_question_tool,
    create_trending_questions_tool,
)


class ToolRoutingTests(unittest.TestCase):
    def test_local_question_bank_requires_web_attempt_first(self):
        state = ToolRoutingState()
        local_tool = create_question_tool((), state)

        result = json.loads(local_tool.invoke({"keyword": "Java"}))

        self.assertEqual(result["status"], "web_search_required")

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

        self.assertTrue(state.web_succeeded)
        self.assertEqual(result["status"], "web_search_succeeded")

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
        local_result = json.loads(local_tool.invoke({"keyword": "Java"}))

        self.assertEqual(web_result["status"], "insufficient_results")
        self.assertFalse(state.web_succeeded)
        self.assertIn("question", local_result)


if __name__ == "__main__":
    unittest.main()
