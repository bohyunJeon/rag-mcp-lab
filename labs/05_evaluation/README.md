# Lab 05. RAG 평가 — "좋아졌다"를 숫자로 말하기

## 개념
RAG 품질은 두 층으로 나눠서 잰다.

| 층 | 질문 | 지표 |
|---|---|---|
| 검색 | 정답 청크를 가져왔나? | **Recall@k**(상위 k개 안에 정답이 있는 비율), **MRR**(정답 순위의 역수 평균) |
| 생성 | 가져온 근거로 맞게 답했나? | Faithfulness(근거 충실도), Answer relevance — 보통 LLM-as-judge로 잰다 (RAGAS 등) |

검색이 틀리면 생성은 반드시 틀린다. 그래서 **검색 평가부터** 한다.

## 골든 셋
[`data/eval/golden.jsonl`](../../data/eval/golden.jsonl) — 질문마다 정답 문서·섹션을 적어 둔다.
일부러 **문서에 없는 표현**(법카, 호텔비, 당일치기, 노션 구독료)으로 물었다. 실제 사용자는 규정 문구대로 묻지 않는다.

## 직접 구현하기
1. 위 개념을 읽고, 아래 "관찰 포인트"의 질문에 먼저 답을 적어 보세요.
2. `evaluate.py`의 `TODO(Lab 05)` `evaluate`를 구현합니다. docstring에 요구사항과 힌트가 있습니다.
3. 채점: `uv run pytest tests/test_lab05_eval.py -v`
4. 통과하면 아래 실습 명령으로 실제 데이터에서 결과를 관찰합니다.

## 실습
```bash
uv run python labs/05_evaluation/run.py
```
결과 예시(HashEmbedder, 키 없음):

| 청킹 | 검색 | Recall@3 | MRR |
|---|---|---|---|
| heading | keyword | 0.93 | 0.82 |
| heading | vector | 0.80 | 0.72 |
| heading | hybrid | **1.00** | **0.86** |

`.env`에 API 키를 넣고(`EMBED_BACKEND=api`) 다시 돌려 **실제 임베딩 모델**의 vector 점수가 어떻게 바뀌는지 비교하세요.

## 관찰 포인트
- 실패한 질문(✗)은 왜 실패했나? 청킹 문제인가, 임베딩 문제인가, 질문 표현 문제인가?
- 15문항으로 0.93과 1.00의 차이는 1문항이다. 골든 셋 크기와 결론의 신뢰도.

## 과제
1. `run.py`의 TODO 두 개
2. `tests/test_lab05_eval.py::test_quality_baseline_on_golden_set`처럼 **품질 기준선을 CI에 거는 이유**를 정리하세요.
3. (도전) 생성 평가: 답변과 근거 청크를 LLM에 주고 "답변의 모든 주장이 근거에 있는가? yes/no"를 판정하게 해 보세요.

## 기술위키 정리 포인트
- 개선 실험의 순서: 골든 셋 → 기준선 측정 → 한 가지만 바꾸기 → 재측정
- 지표 해석의 함정: 작은 골든 셋, 질문 표현 편향
