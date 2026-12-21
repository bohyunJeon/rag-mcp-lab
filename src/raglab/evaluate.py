"""검색 품질 평가: Recall@k, MRR.

"RAG가 잘 된다/안 된다"를 느낌이 아니라 숫자로 말하기 위한 최소 도구.
정답 셋(golden set)은 질문마다 '정답이 들어 있는 문서와 섹션'을 적어 둔다.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .chunking import Chunk
from .config import DATA_DIR
from .retriever import HybridRetriever

GOLDEN = DATA_DIR / "eval" / "golden.jsonl"


@dataclass
class Case:
    question: str
    doc: str
    section: str  # 정답 섹션 제목의 일부 (fixed 청킹이면 본문 키워드로 판단)
    keyword: str


def load_golden(path: Path = GOLDEN) -> list[Case]:
    return [Case(**json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def is_relevant(chunk: Chunk, case: Case) -> bool:
    if chunk.meta.get("doc") != case.doc:
        return False
    if chunk.meta.get("section"):
        return case.section in chunk.meta["section"]
    return case.keyword in chunk.text  # 섹션 정보가 없는 fixed 청크


def evaluate(retriever: HybridRetriever, cases: list[Case], k: int = 3, mode: str = "hybrid") -> dict:
    """[Lab 05] 골든 셋으로 검색 품질을 잰다.

    각 case마다 retriever.search(case.question, k=k, mode=mode)를 실행하고
    is_relevant(청크, case)가 처음 True가 되는 순위 rank(1부터)를 찾는다.
    - Recall@k = 정답을 찾은 case 수 / 전체 case 수
    - MRR      = (찾은 case의 1/rank 합) / 전체 case 수
    반환: {"recall@k": float, "mrr": float, "k": k, "n": 전체 수, "misses": [못 찾은 질문들]}
    질문: Recall@3이 같아도 MRR이 다르면 무엇이 다른 걸까요?
    """
    found, rr_sum, misses = 0, 0.0, []
    
    for case in cases:
        hits = retriever.search(case.question, k=k, mode=mode)
        rank = None
        for i, (chunk, _) in enumerate(hits, start=1):   # 1위부터 차례로
            if is_relevant(chunk, case):
                rank = i                                   # 처음 정답 순위 (2번: 첫 번째만)
                break
        if rank is None:
            misses.append(case.question)                   # 못 찾음
        else:
            found += 1
            rr_sum += 1 / rank                             # 1/순위 누적
    
    n = len(cases)

    return {
        "recall@k": found / n if n else 0.0,
        "mrr": rr_sum / n if n else 0.0,
        "k": k,
        "n": n,
        "misses": misses,
    }
