"""应用配置加载与校验。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ConfigurationError(RuntimeError):
    """配置缺失或无效。"""


@dataclass(frozen=True)
class Settings:
    model: str
    api_key: str
    base_url: str
    temperature: float
    max_completion_tokens: int
    timeout: int
    thinking: str
    system_prompt: str
    database_path: Path
    knowledge_directory: Path
    knowledge_database_path: Path
    knowledge_priority: str
    max_answers: int


def load_settings(
    config_path: Path | None = None, *, require_api_key: bool = True
) -> Settings:
    path = config_path or PROJECT_ROOT / "config.json"
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
        model_cfg = cfg["config"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ConfigurationError(f"无法读取配置文件 {path}: {exc}") from exc

    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if require_api_key and not api_key:
        raise ConfigurationError(
            "缺少 DEEPSEEK_API_KEY。请参考 .env.example 在当前终端设置环境变量。"
        )

    model = str(model_cfg.get("model", "")).strip()
    base_url = str(model_cfg.get("base_url", "")).strip()
    if not model or not base_url:
        raise ConfigurationError("config.json 必须包含非空的 model 和 base_url")

    legacy_database = PROJECT_ROOT / "interviews.db"
    default_database = (
        legacy_database if legacy_database.exists() else PROJECT_ROOT / "var" / "interviews.db"
    )
    database_path = Path(
        os.getenv("INTERVIEW_DB_PATH", str(default_database))
    ).expanduser()
    interview_cfg = cfg.get("interview", {})
    priority = str(interview_cfg.get("knowledge_priority", "web")).strip().casefold()
    if priority not in {"web", "local"}:
        raise ConfigurationError("interview.knowledge_priority 只能是 web 或 local")
    return Settings(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=float(model_cfg.get("temperature", 0.5)),
        max_completion_tokens=int(model_cfg.get("max_completion_tokens", 1500)),
        timeout=int(model_cfg.get("timeout", 90)),
        thinking=str(model_cfg.get("thinking", "disabled")),
        system_prompt=str(cfg.get("sp", "")),
        database_path=database_path,
        knowledge_directory=Path(
            os.getenv("KNOWLEDGE_DIR", str(PROJECT_ROOT / "knowledge"))
        ).expanduser(),
        knowledge_database_path=Path(
            os.getenv("KNOWLEDGE_DB_PATH", str(PROJECT_ROOT / "var" / "knowledge.db"))
        ).expanduser(),
        knowledge_priority=priority,
        max_answers=max(1, int(interview_cfg.get("max_answers", 6))),
    )
