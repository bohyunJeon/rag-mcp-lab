"""환경 변수 설정. .env 파일이 있으면 읽는다."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
POLICY_DIR = DATA_DIR / "policies"
DB_PATH = DATA_DIR / "erp.db"
INDEX_DIR = DATA_DIR / "index"

load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    base_url: str
    api_key: str
    chat_model: str
    embed_backend: str  # "api" | "local"
    embed_model: str

    @property
    def has_llm(self) -> bool:
        return bool(self.api_key) and self.api_key != "sk-..."


def get_settings() -> Settings:
    return Settings(
        base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
        api_key=os.getenv("LLM_API_KEY", ""),
        chat_model=os.getenv("CHAT_MODEL", "gpt-4o-mini"),
        embed_backend=os.getenv("EMBED_BACKEND", "local"),
        embed_model=os.getenv("EMBED_MODEL", "text-embedding-3-small"),
    )
