"""Lab 05 채점: uv run pytest tests/test_lab05_eval.py -v

마지막 테스트(품질 기준선)는 Lab 01·02를 모두 구현해야 통과한다.
"""

from raglab.chunking import Chunk
from raglab.embeddings import HashEmbedder
from raglab.evaluate import Case, evaluate, load_golden


class FakeRetriever:
    def __init__(self, answers):
        self.answers = answers

    def search(self, q, k=3, mode="hybrid"):
        return [(c, 1.0) for c in self.answers[q][:k]]


def ch(doc, section):
    return Chunk(f"{doc}#{section}", "", {"doc": doc, "section": section})


def test_recall_and_mrr():
    cases = [Case("q1", "d", "한도", ""), Case("q2", "d", "증빙", ""), Case("q3", "d", "분실", "")]
    r = FakeRetriever(
        {
            "q1": [ch("d", "한도")],  # rank 1
            "q2": [ch("d", "숙박"), ch("d", "증빙")],  # rank 2
            "q3": [ch("d", "숙박"), ch("e", "분실")],  # 문서가 달라 실패
        }
    )
    res = evaluate(r, cases, k=3)
    assert abs(res["recall@k"] - 2 / 3) < 1e-9
    assert abs(res["mrr"] - (1 + 0.5) / 3) < 1e-9
    assert res["misses"] == ["q3"] and res["n"] == 3 and res["k"] == 3


def test_k_limits_results():
    r = FakeRetriever({"q": [ch("d", "x"), ch("d", "한도")]})
    assert evaluate(r, [Case("q", "d", "한도", "")], k=1)["recall@k"] == 0


def test_quality_baseline_on_golden_set():
    """회귀 방지 기준선: 하이브리드 + 제목 청킹은 Recall@3 0.9 이상이어야 한다."""
    from raglab.rag import build_index

    res = evaluate(build_index(HashEmbedder()), load_golden(), k=3, mode="hybrid")
    assert res["recall@k"] >= 0.9, res["misses"]
