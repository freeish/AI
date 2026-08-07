"""兼容启动器；推荐使用 `interview-agent` 或 `python -m interview_agent`。"""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from interview_agent.cli.main import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
