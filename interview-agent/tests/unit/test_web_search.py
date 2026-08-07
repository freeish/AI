import unittest
from unittest.mock import patch

from interview_agent.integrations.web_search import DdgsSearchClient, WebSearchError


class WebSearchTests(unittest.TestCase):
    def test_search_builds_bounded_request_and_cleans_results(self):
        client = DdgsSearchClient()
        raw_results = [
            {
                "title": "Java 高频题",
                "href": "https://example.com/interview",
                "body": "线程池与虚拟线程问题",
            },
            {"title": "bad", "href": "file:///etc/passwd", "body": "bad"},
        ]
        with patch.object(client, "_search", return_value=raw_results) as search:
            result = client.trending_interview_questions(
                "Java", "后端工程师", max_results=100
            )

        search.assert_called_once()
        self.assertEqual(search.call_args.kwargs["max_results"], 8)
        self.assertEqual(search.call_args.kwargs["timelimit"], "y")
        self.assertTrue(result["search_id"].startswith("web-"))
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["rank"], 1)

    def test_wraps_provider_failure(self):
        client = DdgsSearchClient()
        with patch.object(client, "_search", side_effect=RuntimeError("blocked")):
            with self.assertRaisesRegex(WebSearchError, "blocked"):
                client.trending_interview_questions("Python")

    def test_rejects_invalid_time_range(self):
        with self.assertRaisesRegex(WebSearchError, "time_range"):
            DdgsSearchClient().trending_interview_questions(
                "Python", time_range="decade"  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
