"""面向热门面试题的无 Key DDGS 搜索客户端。"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import Literal
from urllib.parse import urlparse

from interview_agent.text import normalize_unicode


TimeRange = Literal["week", "month", "year"]


class WebSearchError(RuntimeError):
    """联网搜索依赖、网络或响应错误。"""


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    content: str
    rank: int


class DdgsSearchClient:
    def __init__(self, *, timeout: int = 10):
        self.timeout = max(1, min(timeout, 30))

    def trending_interview_questions(
        self,
        technology: str,
        role: str = "软件工程师",
        time_range: TimeRange = "year",
        max_results: int = 5,
    ) -> dict:
        technology = technology.strip()[:100]
        role = role.strip()[:100] or "软件工程师"
        if not technology:
            raise WebSearchError("technology 不能为空")
        time_limits = {"week": "w", "month": "m", "year": "y"}
        if time_range not in time_limits:
            raise WebSearchError("time_range 只支持 week、month 或 year")

        query = f"{technology} {role} 最新 热门 高频 面试题 面试经验"
        limit = max(1, min(int(max_results), 8))
        try:
            raw_results = self._search(
                query=query,
                timelimit=time_limits[time_range],
                max_results=limit,
            )
        except ImportError as exc:
            raise WebSearchError("缺少 ddgs 依赖，请执行 pip install -e .") from exc
        except Exception as exc:
            raise WebSearchError(f"DDGS 搜索失败：{exc}") from exc

        results: list[SearchResult] = []
        for item in raw_results or []:
            result = self._clean_result(item, len(results) + 1)
            if result:
                results.append(result)
        search_id = "web-" + hashlib.sha256(query.encode()).hexdigest()[:12]
        return {
            "search_id": search_id,
            "query": query,
            "time_range": time_range,
            "results": [asdict(result) for result in results],
        }

    def _search(self, *, query: str, timelimit: str, max_results: int):
        from ddgs import DDGS

        return DDGS(timeout=self.timeout).text(
            query,
            region="cn-zh",
            safesearch="moderate",
            timelimit=timelimit,
            max_results=max_results,
            backend="auto",
        )

    @staticmethod
    def _clean_result(item: object, rank: int) -> SearchResult | None:
        if not isinstance(item, dict):
            return None
        url = str(item.get("href") or item.get("url") or "").strip()
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return None
        return SearchResult(
            title=normalize_unicode(str(item.get("title", ""))).strip()[:200],
            url=url[:1000],
            content=normalize_unicode(
                str(item.get("body") or item.get("content") or "")
            ).strip()[:600],
            rank=rank,
        )
