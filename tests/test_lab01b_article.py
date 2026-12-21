import pytest
"""Lab 01 심화 채점: uv run pytest tests/test_lab01b_article.py -v

표준 Markdown이 아닌 법령식 규정(data/raw/travel_rules.txt)을 조문 단위로 자른다.
마지막 테스트(검색 품질)는 Lab 02·05까지 구현해야 통과한다.
"""

from raglab.chunking import by_article, by_heading
from raglab.config import DATA_DIR

TEXT = (DATA_DIR / "raw" / "travel_rules.txt").read_text(encoding="utf-8")


def chunks():
    return by_article("travel_rules", TEXT)


def test_markdown_chunker_finds_nothing():
    """출발점: '#' 제목이 없으니 by_heading은 아무것도 못 자른다. 그래서 새 청커가 필요하다."""
    assert by_heading("travel_rules", TEXT) == []


def test_sections():
    assert [c.meta["section"] for c in chunks()] == [
        "제1조(목적)",
        "제2조(정의)",
        "제3조(교통비)",
        "제4조(해외 일비)",
        "제5조(가지급)",
        "제6조(사후 정산)",
        "부칙 > 제1조(시행일)",
        "부칙 > 제2조(경과조치)",
    ]


def test_ids_are_unique():
    """부칙에도 '제1조'가 있다. 본칙 제1조와 id가 겹치면 안 된다."""
    ids = [c.id for c in chunks()]
    assert len(ids) == len(set(ids))
    assert "travel_rules#부칙 > 제1조(시행일)" in ids


def test_prefix_uses_document_title():
    c = chunks()[2]
    assert c.text.startswith("[출장여비 지급 규정 > 제3조(교통비)]\n")
    assert c.meta == {"doc": "travel_rules", "section": "제3조(교통비)"}


def test_body_keeps_first_line_and_all_clauses():
    """조문 제목 뒤에 같은 줄로 이어지는 본문(① 철도는...)과 다음 줄의 ②③ 항을 모두 포함한다."""
    body = chunks()[2].text
    assert "① 철도는 일반실을 기준으로" in body and "② 항공은" in body and "③ 자가용을" in body


def test_page_numbers_removed():
    """'- 2 -' 같은 쪽번호는 본문이 아니다 (PDF·HWP 변환 시 흔한 잡음)."""
    assert all("- 2 -" not in c.text and "- 3 -" not in c.text for c in chunks())


def test_preamble_ignored():
    """첫 조문 전의 제목·안내문(※ 가상 회사...)은 청크가 되지 않는다."""
    assert all("가상 회사" not in c.text for c in chunks())


def test_retrieval_quality_baseline():
    """기존 규정 + 조문 청크를 함께 색인했을 때 하이브리드 Recall@3 0.85 이상."""
    from raglab.chunking import load_policies
    from raglab.config import POLICY_DIR
    from raglab.embeddings import HashEmbedder
    from raglab.evaluate import evaluate, load_golden
    from raglab.retriever import HybridRetriever
    from raglab.vectorstore import VectorStore

    store = VectorStore(HashEmbedder())
    store.add(load_policies(POLICY_DIR) + chunks())
    try:
        res = evaluate(HybridRetriever(store), load_golden(DATA_DIR / "eval" / "golden_article.jsonl"), k=3)
    except NotImplementedError:
        pytest.skip("Lab 02(검색)·Lab 05(평가)를 끝낸 뒤에 통과하는 테스트입니다")
    assert res["recall@k"] >= 0.85, res["misses"]
