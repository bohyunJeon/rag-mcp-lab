"""Lab 03 채점: uv run pytest tests/test_lab03_prompt.py -v"""

from raglab.chunking import Chunk
from raglab.rag import SYSTEM, build_messages


def test_message_structure():
    chunks = [Chunk("x", "본문A", {"doc": "expense_policy"}), Chunk("y", "본문B", {"doc": "corporate_card"})]
    msgs = build_messages("한도는?", chunks)
    assert [m["role"] for m in msgs] == ["system", "user"]
    assert msgs[0]["content"] == SYSTEM
    assert msgs[1]["content"] == (
        "<context>\n[1] (expense_policy) 본문A\n\n[2] (corporate_card) 본문B\n</context>\n\n질문: 한도는?"
    )


def test_no_chunks():
    msgs = build_messages("질문", [])
    assert msgs[1]["content"] == "<context>\n\n</context>\n\n질문: 질문"
