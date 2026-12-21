"""MCP 클라이언트 + LLM Tool Calling 에이전트.

흐름:
1. MCP 서버를 하위 프로세스로 띄우고(stdio) 세션을 연다.
2. 서버의 tool 목록을 가져와 OpenAI tools 형식으로 바꾼다.
3. LLM이 tool_call을 내면 MCP 서버에 call_tool로 전달하고, 결과를 다시 LLM에 넣는다.
4. LLM이 더 이상 도구를 부르지 않으면 최종 답변.

이 루프가 "에이전트"의 최소 구현이다. Claude Desktop·Cursor가 내부에서 하는 일과 같다.
"""

from __future__ import annotations

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SYSTEM = (
    "당신은 ㈜더미테크 ERP 도우미입니다. 규정 질문은 search_policy로 근거를 찾고, "
    "수치 질문은 list_erp_intents로 인텐트를 확인한 뒤 query_erp로 조회하세요. "
    "도구 결과에 없는 내용은 지어내지 마세요. 오늘 기준 연도는 2026년입니다."
)


@asynccontextmanager
async def open_session() -> AsyncIterator[ClientSession]:
    params = StdioServerParameters(command=sys.executable, args=["-m", "raglab.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


def to_openai_tools(tools: Any) -> list[dict[str, Any]]:
    return [
        {"type": "function", "function": {"name": t.name, "description": t.description or "", "parameters": t.input_schema}}
        for t in tools.tools
    ]


async def run(question: str, max_steps: int = 6, verbose: bool = True) -> str:
    from .config import get_settings
    from .llm import client

    llm, model = client(), get_settings().chat_model
    async with open_session() as session:
        tools = to_openai_tools(await session.list_tools())
        messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
        for _ in range(max_steps):
            resp = llm.chat.completions.create(model=model, messages=messages, tools=tools, temperature=0)
            msg = resp.choices[0].message
            if not msg.tool_calls:
                return msg.content or ""
            messages.append(msg.model_dump(exclude_none=True))
            for call in msg.tool_calls:
                args = json.loads(call.function.arguments or "{}")
                if verbose:
                    print(f"  🔧 {call.function.name}({json.dumps(args, ensure_ascii=False)})")
                result = await session.call_tool(call.function.name, args)
                text = "\n".join(c.text for c in result.content if getattr(c, "type", "") == "text")
                messages.append({"role": "tool", "tool_call_id": call.id, "content": text})
        return "최대 단계 수를 넘었습니다."


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "개발팀 올해 예산 집행률이 몇 %야? 그리고 500만 원 전표는 누가 승인해?"
    print(asyncio.run(run(q)))
