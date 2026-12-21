"""[Lab 01] 문서를 검색 단위(청크)로 나누는 두 가지 전략.

- fixed_size: 글자 수 기준으로 자르고 겹침(overlap)을 둔다. 단순하지만 문맥이 잘린다.
- by_heading: Markdown 제목 구조를 따라 자르고 제목 경로를 메타데이터로 남긴다.

채점: uv run pytest tests/test_lab01_chunking.py
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Chunk:
    id: str
    text: str
    meta: dict[str, str] = field(default_factory=dict)


def fixed_size(doc_name: str, text: str, *, size: int = 300, overlap: int = 50) -> list[Chunk]:
    """text를 size 글자씩 자르되, 다음 청크가 앞 청크의 마지막 overlap 글자와 겹치게 한다.

    요구사항
    - overlap >= size 이면 ValueError (왜 그래야 할까요? 무한 루프를 생각해 보세요)
    - 각 청크는 strip() 하고, 비어 있으면 버린다
    - Chunk(id=f"{doc_name}:{i}", text=..., meta={"doc": doc_name, "section": ""})
      i는 0부터, 버린 청크는 번호를 쓰지 않는다

    힌트: 다음 시작 위치는 start + (size - overlap)
    """
    # TODO(Lab 01-1)
    raise NotImplementedError


_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def by_heading(doc_name: str, text: str, *, max_level: int = 3) -> list[Chunk]:
    """제목(# ~ max_level개의 #)을 만날 때마다 새 청크를 시작한다.

    요구사항
    - 현재 제목 경로를 유지한다. 예: ["경비 지출 규정", "2. 접대비", "2.1 한도"]
      level 2 제목을 만나면 경로는 [level1, 새 제목]이 된다 (더 깊은 단계는 버림)
    - 청크 본문 앞에 "[경로를 ' > '로 이은 문자열]\\n"을 붙인다  ← 이게 왜 검색에 도움이 될까요?
    - 본문이 비어 있는 제목(바로 하위 제목이 오는 경우)은 청크를 만들지 않는다
    - '>'로 시작하는 인용(면책 문구) 줄은 본문에서 뺀다
    - max_level보다 깊은 제목은 제목으로 보지 않고 본문에 포함한다
    - Chunk(id=f"{doc_name}#{section}", text=..., meta={"doc": doc_name, "section": section})

    힌트: 본문 줄을 buf에 모으다가, 새 제목을 만나거나 문서가 끝나면 flush 한다
    """
    # TODO(Lab 01-2)
    raise NotImplementedError


def load_policies(policy_dir: Path, strategy: str = "heading", **kw) -> list[Chunk]:
    fn = by_heading if strategy == "heading" else fixed_size
    out: list[Chunk] = []
    for p in sorted(policy_dir.glob("*.md")):
        out.extend(fn(p.stem, p.read_text(encoding="utf-8"), **kw))
    return out
