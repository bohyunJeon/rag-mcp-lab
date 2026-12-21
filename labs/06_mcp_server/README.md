# Lab 06. MCP 서버 만들기

## 개념
**MCP(Model Context Protocol)** 는 LLM 앱이 외부 도구·데이터에 붙는 **표준 규격**이다. "AI용 USB-C"라고 부른다.

```
[Host: Claude Desktop / Cursor / 내 Agent]
      └─ MCP Client ──(JSON-RPC: stdio 또는 HTTP)──> MCP Server ──> ERP DB, 규정 문서
```

MCP 이전에는 앱마다 도구 연동을 따로 만들었다(N개 앱 × M개 도구). MCP 서버를 한 번 만들면 모든 MCP 호스트에서 쓴다.

| 기본 요소 | 누가 쓰나 | 이 서버에서 |
|---|---|---|
| **Tools** | LLM이 판단해서 호출 | `search_policy`, `query_erp`, `list_erp_intents` |
| **Resources** | 앱/사용자가 골라서 컨텍스트로 첨부 | `policy://{name}` |
| **Prompts** | 사용자가 고르는 템플릿 | `policy_qa` |

코드: [`mcp_server.py`](../../src/raglab/mcp_server.py) (mcp Python SDK 2.x의 `MCPServer`)

## 설계 포인트 (면접에서 말할 거리)
1. **SQL을 받지 않는다**: `query_erp`는 intent + params만 받는다. Lab 04의 검증 로직을 그대로 재사용.
2. **에러를 예외 대신 결과로 돌려준다**: `{"error": "dept는 (...) 중 하나"}` → LLM이 읽고 스스로 고쳐서 다시 호출한다.
3. **docstring이 곧 프롬프트**: 도구 설명이 LLM의 도구 선택 기준이 된다. "언제 쓰라"를 적는다.
4. **리소스 경로 조작 방지**: `policy://../../.env` 같은 요청을 막는다 (`test_mcp_resource_blocks_path_traversal`).

## 직접 구현하기
1. 위 개념을 읽고, 아래 "관찰 포인트"의 질문에 먼저 답을 적어 보세요.
2. `mcp_server.py`의 `TODO(Lab 06-1)` `search_policy`, `TODO(Lab 06-2)` `query_erp`를 구현합니다. docstring에 요구사항과 힌트가 있습니다.
3. 채점: `uv run pytest tests/test_lab06_mcp.py -v`
4. 통과하면 아래 실습 명령으로 실제 데이터에서 결과를 관찰합니다.

## 실습
```bash
# 1) 클라이언트로 직접 호출 (LLM 없음)
uv run python labs/06_mcp_server/run.py

# 2) MCP Inspector로 GUI 점검 (Node.js 필요)
npx @modelcontextprotocol/inspector uv run python -m raglab.mcp_server

# 3) Claude Code에 연결해서 대화로 써 보기
claude mcp add erp-assistant -- uv --directory "$(pwd)" run python -m raglab.mcp_server
#    → Claude Code에서 "개발팀 올해 예산 집행률 알려줘"
```

Claude Desktop은 `claude_desktop_config.json`에 추가한다:
```json
{ "mcpServers": { "erp-assistant": {
    "command": "uv", "args": ["--directory", "/절대경로/rag-mcp-lab", "run", "python", "-m", "raglab.mcp_server"] } } }
```

## 관찰 포인트
- `tools/list`의 `input_schema`(JSON에서는 `inputSchema`)는 어디서 왔나? (함수 타입 힌트 → JSON Schema 자동 생성)
- 잘못된 파라미터 호출 결과를 LLM이 받으면 다음에 무엇을 할까?
- 키 없이(HashEmbedder) 돌리면 "주말에 법인카드"가 '2.2 제한 시간'이 아니라 '1. 발급 대상'을 먼저 가져온다. 왜일까? API 임베딩으로 바꾸면 어떻게 되나?

## 과제
1. `run.py`의 TODO
2. transport를 `streamable-http`로 바꿔(`mcp.run("streamable-http")`) 원격 서버로 띄워 보세요. 인증은 어떻게 붙일까요?

## 기술위키 정리 포인트
- MCP vs 기존 Function Calling: Function Calling은 "모델이 함수를 고르는 기능", MCP는 "도구를 노출·발견·호출하는 표준"
- MCP vs A2A: MCP는 에이전트 ↔ 도구, A2A(Agent2Agent)는 에이전트 ↔ 에이전트 간 협업 규격
