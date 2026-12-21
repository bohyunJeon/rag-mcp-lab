"""OpenAI 호환 Chat API 래퍼.

base_url만 바꾸면 OpenAI, vLLM, Ollama 어디든 같은 코드로 붙는다.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from openai import OpenAI

from .config import get_settings


class LLMNotConfigured(RuntimeError):
    pass


@lru_cache(maxsize=1)
def client() -> OpenAI:
    s = get_settings()
    if not s.has_llm:
        raise LLMNotConfigured(".env에 LLM_API_KEY를 설정하세요 (.env.example 참고).")
    return OpenAI(base_url=s.base_url, api_key=s.api_key)


def chat(messages: list[dict[str, Any]], *, temperature: float = 0.0, **kwargs: Any) -> str:
    resp = client().chat.completions.create(
        model=get_settings().chat_model,
        messages=messages,
        temperature=temperature,
        **kwargs,
    )
    return resp.choices[0].message.content or ""


def chat_json(messages: list[dict[str, Any]]) -> dict[str, Any]:
    """JSON 객체로 답하게 하고 파싱한다. (vLLM·Ollama도 response_format을 지원한다)"""
    text = chat(messages, response_format={"type": "json_object"})
    return json.loads(text)
