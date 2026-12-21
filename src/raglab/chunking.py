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

    if overlap >= size:
        raise ValueError("overlap은 size보다 작아야 합니다")

    chunks = []
    start, i = 0, 0

    while start < len(text):
        piece = text[start : start + size].strip()
        if piece:
            chunks.append(Chunk(f"{doc_name}:{i}", piece, {"doc": doc_name, "section": ""}))
            i += 1
        start += size - overlap
    return chunks;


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
    path = []      # 지금 어느 제목 아래인지 (예: ["경비 지출 규정", "2. 접대비", "2.1 한도"])
    buf = []       # 아직 청크가 되지 않은 본문 줄들
    chunks = []

    def flush():   # "경로와 buf를 합쳐서 하나의 청크를 만듦"
        body = "\n".join(buf).strip()
        if body and path:                      # 본문이 비어 있으면 만들지 않음
            section = " > ".join(path)
            chunks.append(Chunk(f"{doc_name}#{section}", f"[{section}]\n{body}",
                                {"doc": doc_name, "section": section}))
        buf.clear()

    for line in text.splitlines():             # 위에서부터 한 줄씩
        m = _HEADING.match(line)               # 제목인지 확인 (m.group(1)="###", m.group(2)="2.1 한도")
        if m and len(m.group(1)) <= max_level:
            flush()                            # 제목을 만나면 지금까지의 본문을 청크로
            level = len(m.group(1))
            path = path[: level - 1] + [m.group(2).strip()]   # 앞 L-1개 + 새 제목
        elif not line.startswith(">"):         # '>'는 무시, 나머지는 본문
            buf.append(line)

    flush() 
                                       # ← 마지막 buf 처리 ("완료 처리")
    return chunks

def load_policies(policy_dir: Path, strategy: str = "heading", **kw) -> list[Chunk]:
    fn = by_heading if strategy == "heading" else fixed_size
    out: list[Chunk] = []
    for p in sorted(policy_dir.glob("*.md")):
        out.extend(fn(p.stem, p.read_text(encoding="utf-8"), **kw))
    return out


# ---------------------------------------------------------------------------
# [Lab 01 심화] 표준 Markdown이 아닌 법령식 규정(제N조, ①②③)을 조문 단위로 자르기
# 채점: uv run pytest tests/test_lab01b_article.py -v
# ---------------------------------------------------------------------------

_ARTICLE = re.compile(r"^제(\d+)조\(([^)]+)\)\s*(.*)$")  # "제3조(교통비) ① 철도는..." → ("3", "교통비", "① 철도는...")
_PAGE_NO = re.compile(r"^-\s*\d+\s*-$")  # "- 2 -" 같은 쪽번호 (PDF·HWP 변환 시 흔한 잡음)


def by_article(doc_name: str, text: str) -> list[Chunk]:
    """data/raw/travel_rules.txt 같은 법령식 문서를 조문(제N조) 단위로 자른다.

    먼저 원본 파일을 열어 구조를 눈으로 보세요. by_heading과 무엇이 다른가요?

    요구사항
    - 첫 번째 비어 있지 않은 줄이 문서 제목 ("출장여비 지급 규정")
    - "제N조(제목)"으로 시작하는 줄에서 새 청크 시작. section = "제N조(제목)"
      같은 줄에서 조문 제목 뒤에 이어지는 본문(m.group(3))도 본문에 포함
    - "부칙" 줄을 만나면 그 뒤 조문의 section 앞에 "부칙 > "를 붙인다 (본칙 제1조와 id 충돌 방지)
    - 쪽번호 줄("- 2 -")은 버린다
    - 첫 조문 전의 줄(제목, ※ 안내문)은 청크에 넣지 않는다
    - text = "[문서 제목 > section]\\n본문", id = f"{doc_name}#{section}",
      meta = {"doc": doc_name, "section": section}

    힌트: by_heading과 뼈대가 같다(buf에 모으다가 새 조문을 만나면 flush, 마지막에 한 번 더 flush).
         달라지는 건 '무엇을 제목으로 볼 것인가'와 '어떤 줄을 버릴 것인가'뿐이다.
    질문: 실제 HWP·PDF에서 뽑은 텍스트라면 또 어떤 잡음이 있을까요?
    """

    lines = text.splitlines()
    title = next(l.strip() for l in lines if l.strip())   # 첫 비어있지 않은 줄 = 문서 제목
    chunks: list[Chunk] = []
    prefix = ""          # 본칙은 "", 부칙을 만나면 "부칙 > "
    section = None       # 아직 첫 조문 전이면 None
    buf: list[str] = []

    def flush():
        if section and buf:
            chunks.append(Chunk(
                id=f"{doc_name}#{section}",
                text=f"[{title} > {section}]\n" + "\n".join(buf),
                meta={"doc": doc_name, "section": section},
            ))

    for raw in lines:
        line = raw.strip()
        if not line or _PAGE_NO.match(line):   # 빈 줄, 쪽번호 → 버림
            continue
        if line == "부칙":                      # 3번: 접두어 전환
            flush(); buf = []; section = None
            prefix = "부칙 > "
            continue
        m = _ARTICLE.match(line)
        if m:                                   # 1번: 새 조문 시작
            flush()
            section = f"{prefix}제{m.group(1)}조({m.group(2)})"
            buf = [m.group(3)] if m.group(3) else []   # ) 뒤 본문도 살림
        elif section:                           # 2번: 조문 안일 때만 본문에 추가
            buf.append(line)
            
    flush()                                     # 마지막 조문 처리
    return chunks


def load_articles(raw_dir: Path) -> list[Chunk]:
    out: list[Chunk] = []
    for p in sorted(raw_dir.glob("*.txt")):
        out.extend(by_article(p.stem, p.read_text(encoding="utf-8")))
    return out
