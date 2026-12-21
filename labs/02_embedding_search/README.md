# Lab 02. 임베딩과 검색 (벡터 · 키워드 · 하이브리드)

## 개념
- **임베딩**: 텍스트를 고정 길이 벡터로 바꾼 것. 의미가 비슷하면 벡터도 가깝다(코사인 유사도).
- **벡터 DB**: 벡터를 저장하고 "질의 벡터와 가까운 k개"를 찾는 저장소. pgvector·FAISS·Milvus의 본질은
  [`vectorstore.py`](../../src/raglab/vectorstore.py)의 `matrix @ q` 한 줄이다. 수백만 건이면 전수 비교 대신
  ANN 인덱스(HNSW, IVF)로 근사 검색을 한다.
- **BM25(키워드)**: 단어가 얼마나 드물고(IDF) 자주 나오는지(TF)로 점수를 낸다. 숫자·코드·고유명사(계정코드 813 등)에 강하다.
- **하이브리드 + RRF**: 두 검색 결과를 점수 대신 **순위**로 합친다(`1/(60+rank)`). 점수 스케일이 달라도 합칠 수 있다.

| 질의 | 키워드 | 벡터(의미) |
|---|---|---|
| "법카로 골프" | '법카'가 문서에 없어 약함 | '법인카드'와 가깝게 임베딩되면 강함 |
| "100만 원 이상 물품" | 숫자 그대로 매칭 → 강함 | 숫자 의미가 흐려 약함 |

## 두 임베더
- `HashEmbedder`: 글자 n-gram 해싱. **API 키 없이** 돌아가지만 사실상 키워드 검색이다(의미를 모름).
- `ApiEmbedder`: OpenAI 호환 `/embeddings`. `.env`에서 `EMBED_BACKEND=api`.
  vLLM으로 임베딩 모델(예: `BAAI/bge-m3`)을 띄우면 내부망에서도 같은 코드로 동작한다.

## 직접 구현하기
1. 위 개념을 읽고, 아래 "관찰 포인트"의 질문에 먼저 답을 적어 보세요.
2. `vectorstore.py`의 `TODO(Lab 02-1)` 벡터 검색, `retriever.py`의 `TODO(Lab 02-2)` BM25, `TODO(Lab 02-3)` RRF를 구현합니다. docstring에 요구사항과 힌트가 있습니다.
3. 채점: `uv run pytest tests/test_lab02_search.py -v`
4. 통과하면 아래 실습 명령으로 실제 데이터에서 결과를 관찰합니다.

## 실습
```bash
uv run python labs/02_embedding_search/run.py
```

## 관찰 포인트
- HashEmbedder의 vector 결과가 keyword 결과와 비슷한 이유는?
- API 임베딩으로 바꾸면 "호텔비 → 숙박비" 같은 동의어 질의가 어떻게 달라지나?

## 과제
1. `run.py`의 TODO (인덱스 저장·불러오기)
2. `VectorStore.load`가 임베더 이름이 다르면 에러를 내는 이유를 설명하세요. (힌트: 다른 모델의 벡터 공간은 비교 불가)
3. (도전) pgvector로 옮겨 보기: `CREATE EXTENSION vector; CREATE TABLE chunks(id text, emb vector(1536));`
   `ORDER BY emb <=> :q LIMIT 3` — `<=>`가 코사인 거리입니다.

## 기술위키 정리 포인트
- 벡터 검색만으로 부족한 경우(코드·숫자·고유명사)와 하이브리드가 필요한 이유
- 임베딩 모델을 바꾸면 인덱스를 전부 다시 만들어야 한다(운영 관점)
