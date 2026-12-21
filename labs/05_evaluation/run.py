"""Lab 05. 검색 품질을 숫자로: uv run python labs/05_evaluation/run.py"""

from raglab.chunking import load_policies
from raglab.config import POLICY_DIR
from raglab.embeddings import default_embedder
from raglab.evaluate import evaluate, load_golden
from raglab.retriever import HybridRetriever
from raglab.vectorstore import VectorStore

cases = load_golden()
emb = default_embedder()
print(f"골든 셋 {len(cases)}문항, embedder={emb.name}\n")
print(f"{'청킹':8} {'검색':8} {'Recall@3':>9} {'MRR':>6}")

for strategy, kw in [("fixed", {"size": 120, "overlap": 20}), ("heading", {})]:
    store = VectorStore(emb)
    store.add(load_policies(POLICY_DIR, strategy, **kw))
    retriever = HybridRetriever(store)
    for mode in ("keyword", "vector", "hybrid"):
        res = evaluate(retriever, cases, k=3, mode=mode)
        print(f"{strategy:8} {mode:8} {res['recall@k']:>9.2f} {res['mrr']:>6.2f}")
        for q in res["misses"]:
            print(f"{'':18}✗ {q}")

# TODO(과제 1): k를 1, 5로 바꿔 보세요. Recall은 오르는데 왜 무작정 k를 키우면 안 될까요?
# TODO(과제 2): golden.jsonl에 '규정에 없는 질문'을 추가하려면 평가 지표를 어떻게 바꿔야 할까요?
