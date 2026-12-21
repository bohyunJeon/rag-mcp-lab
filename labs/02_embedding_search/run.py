"""Lab 02. 임베딩과 검색 방식 비교: uv run python labs/02_embedding_search/run.py"""

from raglab.config import get_settings
from raglab.embeddings import ApiEmbedder, HashEmbedder
from raglab.rag import build_index

QUERIES = [
    "법카로 골프 쳐도 돼?",          # 약어(법카) + 구어체
    "부산 출장 가면 호텔비 얼마까지 돼?",  # 동의어(호텔비 ↔ 숙박비)
    "100만 원 이상 물품 계정",          # 숫자 조건 → 키워드 검색이 유리
]

embedders = [HashEmbedder()]
if get_settings().has_llm:
    embedders.append(ApiEmbedder())
else:
    print("※ .env에 API 키가 없어 HashEmbedder만 비교합니다. 키를 넣으면 API 임베딩도 함께 비교합니다.\n")

for emb in embedders:
    r = build_index(emb)
    print(f"########## embedder = {emb.name}")
    for q in QUERIES:
        print(f"\nQ: {q}")
        for mode in ("keyword", "vector", "hybrid"):
            top = r.search(q, k=2, mode=mode)
            print(f"  [{mode:7}] " + " | ".join(f"{c.meta['section'].split(' > ')[-1]}({s:.3f})" for c, s in top))

# TODO(과제): VectorStore.save/load로 인덱스를 data/index에 저장하고, 다시 불러와 같은 결과가 나오는지 확인하세요.
