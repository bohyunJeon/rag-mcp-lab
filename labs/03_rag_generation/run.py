"""Lab 03. 검색 결과로 답변 생성: uv run python labs/03_rag_generation/run.py ["질문"]"""

import sys

from raglab.config import get_settings
from raglab.rag import answer, build_index, build_messages

question = " ".join(sys.argv[1:]) or "거래처 접대에 70만 원 쓰려면 뭐가 필요해?"
retriever = build_index()
hits = [c for c, _ in retriever.search(question, k=3)]

print("=== LLM에 실제로 들어가는 프롬프트 ===")
for m in build_messages(question, hits):
    print(f"\n[{m['role']}]\n{m['content']}")

if get_settings().has_llm:
    print("\n=== 답변 ===")
    print(answer(question, retriever).text)
else:
    print("\n※ .env에 API 키를 넣으면 위 프롬프트로 실제 답변을 생성합니다.")

# TODO(과제 1): 규정에 없는 질문("재택근무 수당은 얼마야?")을 넣고 '찾을 수 없습니다'라고 답하는지 확인하세요.
# TODO(과제 2): SYSTEM 프롬프트의 규칙 1·2를 지우고 같은 질문을 해 보세요. 무엇이 달라지나요?
