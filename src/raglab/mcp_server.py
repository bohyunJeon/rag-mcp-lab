"""ERP 도우미 MCP 서버.

MCP(Model Context Protocol)는 "LLM 앱(호스트)이 외부 도구·데이터에 붙는 표준 규격"이다.
이 서버를 한 번 만들면 Claude Desktop, Claude Code, Cursor, 직접 만든 Agent 어디서든 같은 도구를 쓴다.

노출하는 것:
- Tools     : LLM이 호출하는 함수 (search_policy, query_erp, list_erp_intents)
- Resources : LLM 앱이 읽어 가는 데이터 (policy://{name})
- Prompts   : 재사용 프롬프트 템플릿 (policy_qa)

실행:  uv run python -m raglab.mcp_server        (stdio)
점검:  npx @modelcontextprotocol/inspector uv run python -m raglab.mcp_server   (Node 필요)

SDK: mcp 2.x (1.x의 FastMCP가 MCPServer로 이름이 바뀌었다)
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from mcp.server.mcpserver import MCPServer

from .config import POLICY_DIR
from .rag import build_index
from .retriever import HybridRetriever
from .sql_tools import INTENTS, InvalidParams, describe_intents, run_intent

mcp = MCPServer("erp-assistant")


@lru_cache(maxsize=1)
def _retriever() -> HybridRetriever:
    return build_index()


@mcp.tool()
def search_policy(query: str, k: int = 3) -> str:
    """회사 재무 규정(경비 지출, 전표 처리, 법인카드)에서 질문과 관련된 조항을 찾습니다.
    한도·기준·절차·승인권자처럼 '규정'을 묻는 질문에 사용하세요."""
    k = max(1, min(k, 10))                     # 1~10으로 줄이기 (에러 방식이면: if not 1 <= k <= 10: return json.dumps({"error": "k는 1~10"}, ensure_ascii=False))
    hits = _retriever().search(query, k=k)
    return json.dumps(
        [
            {"doc": c.meta["doc"], "section": c.meta["section"], "text": c.text, "score": round(s, 4)}
            for c, s in hits
        ],
        ensure_ascii=False,
    )


@mcp.tool()
def list_erp_intents() -> str:
    """query_erp로 실행할 수 있는 ERP 조회 인텐트와 파라미터 목록을 돌려줍니다."""
    return describe_intents()


@mcp.tool()
def query_erp(intent: str, params: dict[str, Any]) -> str:
    """ERP 데이터(전표·예산·거래처)를 미리 정의된 인텐트로 조회합니다. SQL을 직접 받지 않습니다.
    사용 가능한 intent와 params는 list_erp_intents로 확인하세요.
    예: intent="budget_vs_actual", params={"dept": "개발팀", "year": 2026}"""
    try:
        rows = run_intent(intent, params)
        result = {"intent": intent, "rows": rows}
        if INTENTS[intent].note:                     # 집계 기준을 결과에 함께 → LLM이 반드시 읽는다
            result["note"] = INTENTS[intent].note
        return json.dumps(result, ensure_ascii=False)
    except InvalidParams as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)   # 예외 대신 이유를 돌려줌 → 자기교정


@mcp.resource("policy://{name}")
def policy_document(name: str) -> str:
    """규정 원문 (expense_policy, voucher_guide, corporate_card)"""
    path = (POLICY_DIR / f"{name}.md").resolve()
    if path.parent != POLICY_DIR.resolve() or not path.exists():  # 경로 조작 방지
        raise ValueError(f"없는 규정입니다: {name}")
    return path.read_text(encoding="utf-8")


@mcp.prompt()
def policy_qa(question: str) -> str:
    """규정 질문에 근거를 달아 답하게 하는 프롬프트"""
    return (
        f"다음 질문에 답하세요: {question}\n"
        "먼저 search_policy 도구로 근거 조항을 찾고, 찾은 조항만 근거로 답하세요. "
        "수치 데이터가 필요하면 list_erp_intents를 보고 query_erp를 쓰세요. 근거가 없으면 모른다고 답하세요."
    )


def main() -> None:
    assert INTENTS  # import 확인용
    mcp.run()  # 기본 transport: stdio


if __name__ == "__main__":
    main()
