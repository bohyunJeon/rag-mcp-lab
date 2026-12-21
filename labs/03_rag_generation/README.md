# Lab 03. RAG 생성 (Retrieve → Augment → Generate)

## 개념
1. **Retrieve**: 질문으로 관련 청크 k개를 찾는다 (Lab 02)
2. **Augment**: 청크에 번호를 붙여 `<context>`로 프롬프트에 넣는다
3. **Generate**: "context만 근거로, 없으면 모른다고, 출처 번호를 달아" 답하게 한다

코드는 [`rag.py`](../../src/raglab/rag.py) 40줄이 전부다. RAG 프레임워크(LangChain, LlamaIndex)도 결국 이 흐름을 감싼 것이다.

## 할루시네이션을 줄이는 장치
| 장치 | 이 저장소에서 |
|---|---|
| 근거 제한 | SYSTEM 규칙 1 "context 안의 내용만" |
| 거절 허용 | 규칙 2 "없으면 찾을 수 없다고" |
| 출처 표시 | 규칙 3 `[1]` + 청크 메타데이터(doc, section) |
| 온도 0 | `chat(temperature=0)` |

## 직접 구현하기
1. 위 개념을 읽고, 아래 "관찰 포인트"의 질문에 먼저 답을 적어 보세요.
2. `rag.py`의 `TODO(Lab 03)` `build_messages`를 구현합니다. docstring에 요구사항과 힌트가 있습니다.
3. 채점: `uv run pytest tests/test_lab03_prompt.py -v`
4. 통과하면 아래 실습 명령으로 실제 데이터에서 결과를 관찰합니다.

## 실습
```bash
uv run python labs/03_rag_generation/run.py
uv run python labs/03_rag_generation/run.py "법인카드 잃어버렸어"
```
API 키가 없어도 **LLM에 들어가는 프롬프트**까지는 확인할 수 있다. 이것을 눈으로 보는 게 이 Lab의 핵심이다.

## 관찰 포인트
- "70만 원 접대" 질문은 한도(50만)와 승인 규정이 한 조항에 있다. k=1이면 답이 충분한가?
- 출처 번호가 실제 청크와 맞는지 직접 대조해 보세요.

## 과제
1. `run.py`의 TODO 두 개
2. 답변의 `[n]`을 파싱해 해당 청크의 `section`으로 바꿔 출력하는 함수를 만들어 보세요.

## 기술위키 정리 포인트
- RAG가 파인튜닝보다 나은 경우(문서가 자주 바뀜, 출처가 필요함, 권한별로 다른 문서)
- "검색이 틀리면 생성도 틀린다" → 다음 Lab에서 검색 품질을 숫자로 잰다
