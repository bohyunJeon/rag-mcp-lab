"""검색기: 벡터 검색, 키워드(BM25) 검색, 둘을 합친 하이브리드(RRF).

벡터 검색은 '의미'에 강하고 키워드 검색은 숫자·고유명사('813', '법인카드')에 강하다.
RRF(Reciprocal Rank Fusion)는 점수 스케일이 다른 두 결과를 '순위'만으로 합친다.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from .chunking import Chunk
from .vectorstore import VectorStore

_TOKEN = re.compile(r"[가-힣]{2,}|[a-zA-Z]+|\d+")


def tokenize(text: str) -> list[str]:
    """아주 단순한 토크나이저: 한글 2글자 이상 덩어리 + 그 2-gram, 영문, 숫자."""
    out: list[str] = []
    for t in _TOKEN.findall(text.lower()):
        out.append(t)
        if re.fullmatch(r"[가-힣]{3,}", t):  # 조사가 붙은 단어도 맞추기 위한 2-gram
            out.extend(t[i : i + 2] for i in range(len(t) - 1))
    return out


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [Counter(tokenize(c.text)) for c in chunks]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / max(len(self.lens), 1)
        df: Counter[str] = Counter()
        for d in self.docs:
            df.update(d.keys())
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[Chunk, float]]:
        """[Lab 02-2] BM25 점수 상위 k개.

        질의 토큰 t가 문서에 있을 때마다 다음을 더한다:
            idf[t] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * 문서길이 / 평균길이))
        - tf: 그 문서에서 t의 등장 횟수 (self.docs[i][t])
        - 문서길이: self.lens[i], 평균길이: self.avg
        질문: k1과 b는 각각 무엇을 조절할까요?
        """

        q_terms = tokenize(query)                      # "접대비 한도" → ["접대비", "한도", ...]
        results = []

        for i, doc in enumerate(self.chunks):          # 모든 청크 반복 (i = 번호)
            score = 0.0
            for t in q_terms:                          # 질문 단어마다
                tf = self.docs[i].get(t, 0)            # 이 청크에 몇 번 나왔나 (없으면 0)
                if tf == 0:
                    continue                           # 2번: 없으면 건너뜀
                norm = 1 - self.b + self.b * self.lens[i] / self.avg   # 길이 보정 (b)
                score += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * norm)
            if score > 0:                              # 3번: 0점은 제외
                results.append((doc, score))

        results.sort(key=lambda x: x[1], reverse=True) # 점수 높은 순

        return results[:k]


def rrf(result_lists: list[list[tuple[Chunk, float]]], k: int = 3, c: int = 60) -> list[tuple[Chunk, float]]:
    """[Lab 02-3] Reciprocal Rank Fusion: 여러 검색 결과를 '순위'로 합친다.

    - 각 결과 목록에서 순위 rank(0부터)인 청크는 1 / (c + rank + 1) 점을 받는다
    - 같은 청크(chunk.id 기준)가 여러 목록에 나오면 점수를 더한다
    - 합산 점수 상위 k개를 (청크, 합산 점수)로 돌려준다
    질문: 벡터 점수(0~1)와 BM25 점수(0~수십)를 그냥 더하면 왜 안 될까요?
    """
    scores: dict[str, float] = {}                 # id → 누적 점수   (Map<String, Double>)
    by_id: dict[str, Chunk] = {}                  # id → 청크 객체    (Map<String, Chunk>)
    
    for results in result_lists:                  # 벡터 결과, BM25 결과 차례로
        for rank, (chunk, _) in enumerate(results):   # rank = 0, 1, 2... (원래 점수는 버림)
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1 / (c + rank + 1)   # 2번: 누적
            by_id[chunk.id] = chunk

    top = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:k]          # 3번: 상위 k개
    
    return [(by_id[cid], s) for cid, s in top]


class HybridRetriever:
    def __init__(self, store: VectorStore):
        self.store = store
        self.bm25 = BM25(store.chunks)

    def search(self, query: str, k: int = 3, mode: str = "hybrid") -> list[tuple[Chunk, float]]:
        if mode == "vector":
            return self.store.search(query, k)
        if mode == "keyword":
            return self.bm25.search(query, k)
        pool = max(k * 3, 10)
        return rrf([self.store.search(query, pool), self.bm25.search(query, pool)], k=k)
