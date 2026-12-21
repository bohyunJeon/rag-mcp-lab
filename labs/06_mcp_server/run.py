"""Lab 06. MCP 서버를 클라이언트로 직접 호출해 보기 (LLM 없음)

uv run python labs/06_mcp_server/run.py

LLM 없이 MCP 프로토콜만 체험한다: initialize → list_tools → call_tool → read_resource
"""

import asyncio
import json

from raglab.mcp_agent import open_session


async def main() -> None:
    async with open_session() as s:
        tools = await s.list_tools()
        print("=== tools/list ===")
        for t in tools.tools:
            print(f"- {t.name}: {(t.description or '').splitlines()[0]}")
            print(f"  inputSchema: {json.dumps(t.input_schema, ensure_ascii=False)}")

        print("\n=== tools/call search_policy ===")
        r = await s.call_tool("search_policy", {"query": "주말에 법인카드", "k": 1})
        print(r.content[0].text)

        print("\n=== tools/call query_erp ===")
        r = await s.call_tool("query_erp", {"intent": "top_vendors", "params": {"year": 2025, "limit": 3}})
        print(r.content[0].text)

        print("\n=== tools/call query_erp (잘못된 파라미터) ===")
        r = await s.call_tool("query_erp", {"intent": "budget_vs_actual", "params": {"dept": "마케팅팀", "year": 2025}})
        print(r.content[0].text)

        print("\n=== resources/read policy://voucher_guide ===")
        res = await s.read_resource("policy://voucher_guide")
        print(res.contents[0].text[:200], "...")


asyncio.run(main())
# TODO(과제): mcp_server.py에 'explain_account(account_name)' 도구를 추가해 계정과목 정의를 돌려주게 해 보세요.
