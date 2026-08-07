import unittest

from interview_agent.llm.prompts import AgentContext, interviewer_prompt


class InterviewerPromptTests(unittest.TestCase):
    def test_declares_tool_priority_and_fallback(self):
        prompt = interviewer_prompt("base", AgentContext("基础知识", (), 0, 6))
        self.assertLess(
            prompt.index("明确要求热门"),
            prompt.index("其他常规面试场景"),
        )
        self.assertIn("联网搜索报错", prompt)
        self.assertIn("回退调用 query_question_bank", prompt)


if __name__ == "__main__":
    unittest.main()
