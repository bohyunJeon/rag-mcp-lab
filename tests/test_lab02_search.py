"""Lab 02 채점: uv run pytest tests/test_lab02_search.py -v  (Lab 01 완료 필요 없음)"""

import numpy as np

from raglab.chunking import Chunk
from raglab.retriever import BM25, rrf
from raglab.vectorstore import VectorStore


class FakeEmbedder:
    """단어 → 고정 벡터. 결과를 손으로 계산할 수 있게 만든 테스트용 임베더."""

    name = "fake"
    VOCAB = {"카드": [1, 0, 0], "출장": [0, 1, 0], "숙박": [0, 0.8, 0.6], "접대": [0, 0, 1]}

    def embed(self, texts):
        out = []
        for t in texts:
            v = np.zeros(3)
            for w, vec in self.VOCAB.items():
                if w in t:
                    v += vec
            n = np.linalg.norm(v)
            out.append(v / n if n else v)
        return np.asarray(out, dtype=np.float32)


CHUNKS = [Chunk("a", "법인카드 규정"), Chunk("b", "출장 일비"), Chunk("c", "숙박비 상한"), Chunk("d", "접대비 한도")]


class TestVectorSearch:
    def store(self):
        s = VectorStore(FakeEmbedder())
        s.add(CHUNKS)
        return s

    def test_empty_store(self):
        assert VectorStore(FakeEmbedder()).search("카드") == []

    def test_top1(self):
        (chunk, score), *_ = self.store().search("카드 분실", k=1)
        assert chunk.id == "a" and abs(score - 1.0) < 1e-5

    def test_order_and_k(self):
        res = self.store().search("출장", k=2)
        assert [c.id for c, _ in res] == ["b", "c"]  # 출장(1.0) > 숙박(0.8)
        assert res[0][1] >= res[1][1]


class TestBM25:
    def test_keyword_match_wins(self):
        bm = BM25([Chunk("a", "법인카드 분실 신고"), Chunk("b", "출장 숙박비"), Chunk("c", "접대비 증빙")])
        assert bm.search("법인카드 분실", k=1)[0][0].id == "a"

    def test_rare_word_scores_higher(self):
        bm = BM25([Chunk("a", "규정 규정 골프장"), Chunk("b", "규정 출장"), Chunk("c", "규정 접대")])
        res = dict((c.id, s) for c, s in bm.search("골프장 규정", k=3))
        assert res["a"] > res["b"] > 0

    def test_no_match_scores_zero(self):
        bm = BM25([Chunk("a", "법인카드"), Chunk("b", "출장")])
        assert all(s == 0 for _, s in bm.search("우주선", k=2))


class TestRRF:
    def test_fusion(self):
        a, b, c = Chunk("a", ""), Chunk("b", ""), Chunk("c", "")
        fused = rrf([[(a, 0.9), (b, 0.5)], [(b, 30.0), (c, 10.0)]], k=3, c=60)
        assert fused[0][0].id == "b"  # 두 목록에 모두 등장
        assert abs(fused[0][1] - (1 / 62 + 1 / 61)) < 1e-9
        assert {x.id for x, _ in fused} == {"a", "b", "c"}

    def test_k(self):
        a, b = Chunk("a", ""), Chunk("b", "")
        assert len(rrf([[(a, 1), (b, 1)]], k=1)) == 1
