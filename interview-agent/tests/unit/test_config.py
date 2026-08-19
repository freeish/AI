import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from interview_agent.config import ConfigurationError, load_settings


class ConfigTests(unittest.TestCase):
    def _config(self, directory: str) -> Path:
        path = Path(directory) / "config.json"
        path.write_text(json.dumps({
            "config": {"model": "test", "base_url": "https://example.com"},
            "sp": "prompt",
        }), encoding="utf-8")
        return path

    def test_requires_api_key(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ConfigurationError):
                load_settings(self._config(directory))

    def test_reads_api_key_from_environment(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            os.environ, {"DEEPSEEK_API_KEY": "secret"}, clear=True
        ):
            self.assertEqual(load_settings(self._config(directory)).api_key, "secret")

    def test_rejects_invalid_knowledge_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self._config(directory)
            config = json.loads(path.read_text(encoding="utf-8"))
            config["interview"] = {"knowledge_priority": "unknown"}
            path.write_text(json.dumps(config), encoding="utf-8")
            with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "secret"}, clear=True):
                with self.assertRaises(ConfigurationError):
                    load_settings(path)

if __name__ == "__main__":
    unittest.main()
