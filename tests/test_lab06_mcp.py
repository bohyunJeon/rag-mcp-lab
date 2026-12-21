"""Lab 06 채점: uv run pytest tests/test_lab06_mcp.py -v

MCP 서버를 실제 하위 프로세스로 띄워 클라이언트로 호출한다(LLM 없음).
search_policy는 Lab 01·02 구현이 필요하다.
"""

import json

from raglab.mcp_agent import open_session, to_openai_tools


async def test_tools_are_listed():
    async with open_session() as s:
        tools = await s.list_tools()
        assert {"search_policy", "query_erp", "list_erp_intents"} <= {t.name for t in tools.tools}
        oa = {t["function"]["name"]: t for t in to_openai_tools(tools)}
        assert oa["query_erp"]["function"]["parameters"]["required"] == ["intent", "params"]


async def test_query_erp_ok_and_error():
    async with open_session() as s:
        ok = await s.call_tool("query_erp", {"intent": "budget_vs_actual", "params": {"dept": "재무팀", "year": 2025}})
        data = json.loads(ok.content[0].text)
        assert data["intent"] == "budget_vs_actual" and data["rows"]

        bad = await s.call_tool("query_erp", {"intent": "budget_vs_actual", "params": {"dept": "없는팀", "year": 2025}})
        assert "error" in json.loads(bad.content[0].text)


async def test_search_policy():
    async with open_session() as s:
        res = await s.call_tool("search_policy", {"query": "법인카드 분실", "k": 1})
        hits = json.loads(res.content[0].text)
        assert len(hits) == 1 and hits[0]["doc"] == "corporate_card"
        assert set(hits[0]) == {"doc", "section", "text", "score"}

        many = json.loads((await s.call_tool("search_policy", {"query": "규정", "k": 999})).content[0].text)
        assert len(many) <= 10


async def test_resource_blocks_path_traversal():
    async with open_session() as s:
        ok = await s.read_resource("policy://corporate_card")
        assert "법인카드" in ok.contents[0].text
        try:
            await s.read_resource("policy://..%2F..%2Fpyproject")
        except Exception:
            return
        raise AssertionError("경로 조작이 막혀야 합니다")
