"""가장 단순한 벡터 저장소: numpy 행렬 + 코사인 유사도.

pgvector·FAISS·Milvus도 핵심은 같다. "벡터를 저장하고, 질의 벡터와 가까운 k개를 찾는다".
데이터가 수백만 건이 되면 전수 비교 대신 ANN 인덱스(HNSW, IVF)를 쓴다는 점만 다르다.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .chunking import Chunk
from .embeddings import Embedder


class VectorStore:
    def __init__(self, embedder: Embedder):
        self.embedder = embedder
        self.chunks: list[Chunk] = []
        self.matrix = np.zeros((0, 0), dtype=np.float32)

    def add(self, chunks: list[Chunk]) -> None:
        vecs = self.embedder.embed([c.text for c in chunks])
        self.matrix = vecs if self.matrix.size == 0 else np.vstack([self.matrix, vecs])
        self.chunks.extend(chunks)

    def search(self, query: str, k: int = 3) -> list[tuple[Chunk, float]]:
        """[Lab 02-1] 질의와 가장 가까운 청크 k개를 (청크, 유사도) 목록으로 돌려준다. 유사도 내림차순.

        - 저장된 청크가 없으면 빈 리스트
        - self.matrix: (청크 수, 차원) — 행마다 길이 1로 정규화된 벡터
        - 질의도 self.embedder.embed([query])[0] 으로 벡터화
        - 정규화된 벡터끼리는 내적 = 코사인 유사도. 행렬 곱 한 번으로 전체 점수를 구할 수 있다
        힌트: np.argsort(-scores)[:k]
        """
        if not self.chunks:                        # 1. 저장된 게 없으면 빈 리스트
            return []
        
        q = self.embedder.embed([query])[0]        # 2-1. 질문 → 벡터
        scores = self.matrix @ q                   # 2-2. 청크 30개와 한 번에 내적 (이중 for문과 같음)
        top = np.argsort(-scores)[:k]              # 3. 점수 높은 순 번호, 앞에서 k개
        
        return [(self.chunks[i], float(scores[i])) for i in top]

    # 저장/불러오기: 매번 임베딩 API를 부르지 않도록
    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        np.save(directory / "vectors.npy", self.matrix)
        meta = {"embedder": self.embedder.name, "chunks": [asdict(c) for c in self.chunks]}
        (directory / "chunks.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")

    @classmethod
    def load(cls, directory: Path, embedder: Embedder) -> "VectorStore":
        meta = json.loads((directory / "chunks.json").read_text(encoding="utf-8"))
        if meta["embedder"] != embedder.name:
            raise ValueError(f"인덱스는 {meta['embedder']}로 만들어졌습니다. 같은 임베더로 불러오세요.")
        store = cls(embedder)
        store.matrix = np.load(directory / "vectors.npy")
        store.chunks = [Chunk(**c) for c in meta["chunks"]]
        return store
