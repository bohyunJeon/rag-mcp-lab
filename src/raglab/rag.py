"""RAG = 검색(Retrieve) + 프롬프트 증강(Augment) + 생성(Generate)."""

from __future__ import annotations

from dataclasses import dataclass

from .chunking import Chunk, load_policies
from .config import POLICY_DIR
from .embeddings import Embedder, default_embedder
from .llm import chat
from .retriever import HybridRetriever
from .vectorstore import VectorStore

SYSTEM = """당신은 ㈜더미테크 재무 규정 안내 도우미입니다.
규칙:
1. 반드시 <context> 안의 내용만 근거로 답합니다.
2. 근거가 없으면 "규정에서 찾을 수 없습니다"라고 답합니다. 추측하지 않습니다.
3. 답변 끝에 근거로 쓴 출처 번호를 [1], [2]처럼 표시합니다."""


@dataclass
class Answer:
    text: str
    sources: list[Chunk]


def build_index(embedder: Embedder | None = None, strategy: str = "heading") -> HybridRetriever:
    store = VectorStore(embedder or default_embedder())
    store.add(load_policies(POLICY_DIR, strategy))
    return HybridRetriever(store)


def build_messages(question: str, chunks: list[Chunk]) -> list[dict[str, str]]:
    """[Lab 03] 검색된 청크로 LLM 메시지를 만든다.

    - system: SYSTEM
    - user: "<context>\n" + 청크들 + "\n</context>\n\n질문: {question}"
      각 청크는 "[번호] (문서명) 본문" 형식, 번호는 1부터, 청크 사이는 빈 줄
      문서명은 chunk.meta["doc"]
    질문: 번호를 붙이는 이유는? 문서명은 왜 넣을까요?
    """
    
    blocks = [f"[{i}] ({c.meta['doc']}) {c.text}" for i, c in enumerate(chunks, start=1)]   # 1번: 번호 붙이기
    context = "\n\n".join(blocks)                  # 청크 사이에만 빈 줄 (0개면 "" → 2번 자동 처리)
    user = f"<context>\n{context}\n</context>\n\n질문: {question}"
    
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user},
    ]


def answer(question: str, retriever: HybridRetriever, k: int = 3, mode: str = "hybrid") -> Answer:
    hits = [c for c, _ in retriever.search(question, k=k, mode=mode)]
    return Answer(chat(build_messages(question, hits)), hits)
