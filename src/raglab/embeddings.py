"""임베딩: 텍스트 → 벡터.

- ApiEmbedder: OpenAI 호환 /embeddings 엔드포인트 (의미 기반)
- HashEmbedder: 글자 n-gram 해싱 (키 없이 동작, 사실상 키워드 기반)
두 결과를 비교해 보는 것이 Lab 02의 핵심이다.
"""

from __future__ import annotations

import hashlib
from typing import Protocol

import numpy as np

from .config import get_settings


class Embedder(Protocol):
    name: str

    def embed(self, texts: list[str]) -> np.ndarray: ...


def _normalize(m: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(m, axis=1, keepdims=True)
    return m / np.where(norm == 0, 1, norm)


class HashEmbedder:
    """글자 2~3-gram을 고정 차원에 해싱한다. 학습·테스트용 오프라인 임베더."""

    def __init__(self, dim: int = 1024, ngrams: tuple[int, ...] = (2, 3)):
        self.dim, self.ngrams = dim, ngrams
        self.name = f"hash-{dim}"

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype=np.float32)
        s = "".join(text.lower().split())
        for n in self.ngrams:
            for i in range(len(s) - n + 1):
                h = int.from_bytes(hashlib.md5(s[i : i + n].encode()).digest()[:4], "little")
                v[h % self.dim] += 1.0
        return v

    def embed(self, texts: list[str]) -> np.ndarray:
        return _normalize(np.stack([self._vec(t) for t in texts]))


class ApiEmbedder:
    def __init__(self, model: str | None = None, batch: int = 64):
        from .llm import client

        self._client = client()
        self.model = model or get_settings().embed_model
        self.name = f"api-{self.model}"
        self.batch = batch

    def embed(self, texts: list[str]) -> np.ndarray:
        out = []
        for i in range(0, len(texts), self.batch):
            resp = self._client.embeddings.create(model=self.model, input=texts[i : i + self.batch])
            out.extend(d.embedding for d in resp.data)
        return _normalize(np.asarray(out, dtype=np.float32))


def default_embedder() -> Embedder:
    s = get_settings()
    return ApiEmbedder() if s.embed_backend == "api" and s.has_llm else HashEmbedder()
