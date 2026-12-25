"""Individual API connectivity checks; no LINE, no personal inputs."""
import argparse
import asyncio
import httpx
from config import Settings
from llm_client import LLMClient, LLMError
from search_client import SearchClient, SearchError

async def check(which):
    s=Settings.from_env()
    async with httpx.AsyncClient(timeout=s.timeout) as http:
        if which in ("llm","both"):
            if not s.llm_key: raise SystemExit("請填入 LLM_API_KEY。")
            def validate(v):
                if not isinstance(v,dict) or v.get("ok") is not True:
                    raise ValueError("unexpected JSON")
                return v
            data=await LLMClient(s,http).json('只回傳 JSON：{"ok":true}',{},validate)
            print("LLM OK：",s.llm_model,data)
        if which in ("search","both"):
            if not s.tavily_key: raise SystemExit("請填入 TAVILY_API_KEY。")
            sources=await SearchClient(s,http).search("台灣 公共圖書館 親子閱讀 官方")
            print("Tavily OK：",len(sources),"筆搜尋結果")
            for item in sources[:2]:
                print(item["title"],item["url"])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("which",choices=["llm","search","both"],default="both",nargs="?")
    try:
        asyncio.run(check(p.parse_args().which))
    except (LLMError,SearchError) as e:
        raise SystemExit(str(e))
