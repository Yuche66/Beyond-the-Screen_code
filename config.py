"""Read configuration once per request; never print credentials."""
import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

class ConfigError(RuntimeError):
    pass

@dataclass(frozen=True)
class Settings:
    mode: str = "mock"
    llm_key: str = field(default="", repr=False)
    llm_base_url: str = "https://air.cgu.edu.tw/mercuryapi/v1"
    llm_model: str = "gemma-4-26b-a4b-it"
    llm_api_style: str = "chat"
    tavily_key: str = field(default="", repr=False)
    timeout: float = 60.0
    llm_parallel: int = 3
    offline_full_minutes: float = 120.0
    search_queries_per_agent: int = 3
    search_results_per_query: int = 3
    max_output_tokens: int = 6500

    @classmethod
    def from_env(cls):
        try:
            s = cls(
                mode=os.getenv("AI_MODE", "mock").strip().lower(),
                llm_key=os.getenv("LLM_API_KEY", "").strip(),
                llm_base_url=os.getenv("LLM_BASE_URL", cls.llm_base_url).strip().rstrip("/"),
                llm_model=os.getenv("LLM_MODEL", cls.llm_model).strip(),
                llm_api_style=os.getenv("LLM_API_STYLE", "chat").strip().lower(),
                tavily_key=os.getenv("TAVILY_API_KEY", "").strip(),
                timeout=float(os.getenv("API_TIMEOUT_SECONDS", "60")),
                llm_parallel=int(os.getenv("LLM_PARALLEL", "3")),
                offline_full_minutes=float(os.getenv("OFFLINE_FULL_MINUTES", "120")),
                search_queries_per_agent=int(os.getenv("SEARCH_QUERIES_PER_AGENT", "3")),
                search_results_per_query=int(os.getenv("SEARCH_RESULTS_PER_QUERY", "3")),
                max_output_tokens=int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "6500")),
            )
        except ValueError as e:
            raise ConfigError("請確認 .env 中數值設定。") from e
        s.validate()
        return s

    def validate(self):
        if self.mode not in {"mock", "live"}:
            raise ConfigError("AI_MODE 必須是 mock 或 live。")
        if self.llm_api_style not in {"chat", "responses"}:
            raise ConfigError("LLM_API_STYLE 必須是 chat 或 responses。")
        if not (0 < self.timeout <= 180 and 1 <= self.llm_parallel <= 3
                and 0 < self.offline_full_minutes <= 1440
                and 1 <= self.search_queries_per_agent <= 3
                and 1 <= self.search_results_per_query <= 5
                and 500 <= self.max_output_tokens <= 20000):
            raise ConfigError("API 逾時、並行、搜尋數量或離線分數設定超出範圍。")
        if self.mode == "live" and not all((self.llm_key, self.llm_base_url,
                                           self.llm_model, self.tavily_key)):
            raise ConfigError("Live 模式需設定 LLM_API_KEY、LLM_BASE_URL、LLM_MODEL、TAVILY_API_KEY。")
