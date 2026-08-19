import unittest

from interview_agent.llm.prompts import AgentContext, interviewer_prompt


class InterviewerPromptTests(unittest.TestCase):
    def test_declares_tool_priority_and_fallback(self):
        prompt = interviewer_prompt("base", AgentContext("基础知识", (), 0, 6))
        self.assertLess(
            prompt.index("必须先调用 search_trending_interview_questions"),
            prompt.index("调用 search_local_knowledge"),
        )
        self.assertIn("才调用 query_question_bank 兜底", prompt)

    def test_local_priority_changes_first_tool(self):
        prompt = interviewer_prompt(
            "base", AgentContext("基础知识", (), 0, 6), "local"
        )
        self.assertLess(
            prompt.index("必须先调用 search_local_knowledge"),
            prompt.index("调用 search_trending_interview_questions"),
        )


if __name__ == "__main__":
    unittest.main()
