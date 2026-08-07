import unittest

from interview_agent.text import normalize_unicode


class UnicodeNormalizationTests(unittest.TestCase):
    def test_keeps_normal_chinese_text(self):
        value = "工作了10年，Java后端研发"
        self.assertEqual(normalize_unicode(value), value)

    def test_combines_surrogate_pair(self):
        self.assertEqual(normalize_unicode("候选人\ud83d\ude00"), "候选人😀")

    def test_replaces_isolated_surrogate(self):
        result = normalize_unicode("Java\ud83d后端")
        self.assertEqual(result, "Java�后端")
        result.encode("utf-8")


if __name__ == "__main__":
    unittest.main()
