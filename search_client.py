"""Targeted public web search; only snippets and returned links are used."""
import asyncio
from urllib.parse import urlsplit
import httpx

class SearchError(RuntimeError):
    pass

def safe_url(url):
    try:
        p = urlsplit(url)
        return p.scheme in ("http", "https") and bool(p.hostname) and not p.username and not p.password and len(url) <= 500
    except (TypeError, ValueError):
        return False

class SearchClient:
    def __init__(self, settings, http):
        self.s = settings
        self.http = http
        self.sem = asyncio.Semaphore(3)

    async def search(self, query):
        try:
            async with self.sem:
                response = await self.http.post("https://api.tavily.com/search",
                    headers={"Authorization": "Bearer " + self.s.tavily_key},
                    json={"query": query, "search_depth": "basic",
                          "max_results": self.s.search_results_per_query,
                          "include_answer": False, "include_raw_content": False,
                          "safe_search": True}, timeout=self.s.timeout)
            if response.is_error:
                raise SearchError(f"Tavily API HTTP {response.status_code}，請檢查金鑰與額度。")
            result = response.json()["results"]
            if not isinstance(result, list):
                raise ValueError("invalid search response")
            return [{"title": str(x.get("title", ""))[:120],
                     "url": x["url"], "snippet": str(x.get("content", ""))[:900]}
                    for x in result if isinstance(x, dict) and safe_url(x.get("url", ""))]
        except httpx.HTTPError as e:
            raise SearchError("Tavily 連線失敗或逾時。") from e
        except (ValueError, KeyError, TypeError) as e:
            raise SearchError("Tavily 回應格式不符合預期。") from e

    async def direction(self, name, queries):
        groups = await asyncio.gather(*(self.search(q) for q in queries), return_exceptions=True)
        records, seen, failures = [], set(), 0
        for group in groups:
            if isinstance(group, Exception):
                failures += 1
                continue
            for item in group:
                if item["url"] not in seen:
                    seen.add(item["url"])
                    records.append({"id": f"{name}-{len(records)+1}", **item})
        if failures == len(queries):
            raise SearchError(f"{name} 方向的全部搜尋失敗，請檢查 Tavily API。")
        return {"sources": records, "failed_queries": failures, "query_count": len(queries)}
