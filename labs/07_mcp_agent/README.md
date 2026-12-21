# Lab 07. MCP 클라이언트 + LLM 에이전트

## 개념
에이전트 = **LLM이 도구 호출 여부를 스스로 결정하는 루프**.

```
질문 → LLM ─(tool_calls 있음)→ MCP call_tool → 결과를 messages에 추가 → LLM → ... → (tool_calls 없음) → 최종 답변
```

코드: [`mcp_agent.py`](../../src/raglab/mcp_agent.py) 약 60줄
1. MCP 서버를 stdio 하위 프로세스로 띄우고 `list_tools()`
2. MCP tool 스키마 → OpenAI `tools` 형식으로 변환 (`to_openai_tools`)
3. `max_steps`까지 루프: tool_call → `session.call_tool` → `role: tool` 메시지

OpenAI 호환 API라 **vLLM(Qwen)·Ollama에서도 같은 코드**로 동작한다. 단 모델이 tool calling을 지원해야 한다
(vLLM은 `--enable-auto-tool-choice --tool-call-parser hermes` 옵션).

## 실습 (API 키 필요)
```bash
uv run python -m raglab.mcp_agent "개발팀 올해 예산 집행률이 몇 %야? 그리고 500만 원 전표는 누가 승인해?"
```
출력의 `🔧 도구명(인자)` 줄로 에이전트가 어떤 순서로 도구를 고르는지 본다.
질문 하나에 SQL(예산)과 RAG(규정)가 함께 필요해서, Lab 04의 "두 가지를 묻는 질문" 과제를 에이전트가 푸는 방식을 볼 수 있다.

## 관찰 포인트
- 에이전트가 `list_erp_intents`를 먼저 부르나, 바로 `query_erp`를 부르나?
- 잘못된 부서명을 넣은 질문("마케팅팀 예산")에서 에러 결과를 받고 어떻게 행동하나?

## 과제
1. `max_steps=1`로 줄이면 어떤 질문이 실패하나?
2. 도구 호출 로그(이름, 인자, 소요 시간, 결과 크기)를 JSONL로 남기도록 해 보세요. 운영 관점에서 왜 필요한가?
3. (도전) Lab 04의 라우터 대신 이 에이전트로 골든 셋을 돌려 비교: 정확도, 지연 시간, 토큰 비용

## 기술위키 정리 포인트
- 고정 파이프라인(라우터) vs 에이전트(LLM이 결정): 예측 가능성·비용 vs 유연성
- 에이전트 안전장치: max_steps, 도구별 권한(읽기 전용), 입력 검증, 호출 로그
