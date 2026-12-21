"""Lab 04. 질문 라우팅 (SQL 인텐트 vs 규정 RAG): uv run python labs/04_hybrid_router/run.py"""

import json

from raglab.config import get_settings
from raglab.rag import build_index
from raglab.router import classify, classify_rule
from raglab.sql_tools import InvalidParams, run_intent

QUESTIONS = [
    "개발팀 올해 예산 대비 얼마나 썼어?",
    "2025년 3월 계정별 지출 보여줘",
    "작년 거래처 상위 3개",
    "영업팀 승인대기 전표 있어?",
    "500만 원짜리 전표는 누가 승인해?",
    "인사팀이 교육비로 올해 얼마 썼지?",  # 규칙 기반은 '교육비' ≠ '교육훈련비'라 계정을 못 뽑는다
]

use_llm = get_settings().has_llm
retriever = build_index()
for q in QUESTIONS:
    route = classify(q, use_llm=use_llm)
    print(f"\nQ: {q}\n  → {route.route} {route.intent or ''} {route.params} (by {route.by})")
    if use_llm:
        rule = classify_rule(q)
        if (rule.intent, rule.params) != (route.intent, route.params):
            print(f"  ※ 규칙 기반 결과: {rule.route} {rule.intent} {rule.params}")
    if route.route == "sql":
        try:
            rows = run_intent(route.intent, route.params)
            print("  rows:", json.dumps(rows[:3], ensure_ascii=False))
        except InvalidParams as e:
            print("  ⚠ 파라미터 오류:", e)
    elif route.route == "policy":
        c, _ = retriever.search(q, k=1)[0]
        print("  근거:", c.meta["section"])

# TODO(과제 1): sql_tools.py에 'monthly_trend'(부서별 월별 지출 추이) 인텐트를 추가하고, 라우터가 고르게 만들어 보세요.
# TODO(과제 2): "개발팀 예산 얼마 남았어? 그리고 법카 주말에 써도 돼?"처럼 두 가지를 묻는 질문은 어떻게 처리할까요?
