import unittest

from interview_agent.llm.evaluator import parse_evaluation


class EvaluationParsingTests(unittest.TestCase):
    def test_parses_json_fence(self):
        self.assertEqual(parse_evaluation('```json\n{"score": 4}\n```')["score"], 4)

    def test_parses_short_prefix(self):
        self.assertEqual(parse_evaluation('结果：{"score": 3}')["score"], 3)

    def test_rejects_array(self):
        with self.assertRaises(ValueError):
            parse_evaluation('[{"score": 4}]')


if __name__ == "__main__":
    unittest.main()
