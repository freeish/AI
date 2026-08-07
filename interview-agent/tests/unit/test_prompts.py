import unittest

from interview_agent.llm.prompts import AgentContext, interviewer_prompt


class InterviewerPromptTests(unittest.TestCase):
    def test_declares_tool_priority_and_fallback(self):
        prompt = interviewer_prompt("base", AgentContext("基础知识", (), 0, 6))
        self.assertLess(
            prompt.index("必须先调用 search_trending_interview_questions"),
            prompt.index("才调用 query_question_bank 回退选题"),
        )
        self.assertIn("联网搜索得到至少两个有效来源", prompt)
        self.assertIn("未先联网或联网已成功时不会返回本地题目", prompt)


if __name__ == "__main__":
    unittest.main()
