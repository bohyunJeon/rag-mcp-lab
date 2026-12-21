"""하이브리드 라우터: 질문을 정형(SQL 인텐트) 또는 비정형(규정 RAG)으로 보낸다.

"수치가 필요한 질문은 SQL, 규정·절차 질문은 벡터 검색".
데이터 특성에 맞춰 검색 방법을 고르는 것이 이 Lab의 핵심이다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .sql_tools import ACCOUNTS, DEPTS, INTENTS, describe_intents

ROUTER_PROMPT = """사용자 질문을 분류하세요.
- ERP 데이터의 수치·목록을 묻는 질문이면 아래 인텐트 중 하나를 고르고 파라미터를 추출합니다.
- 규정·절차·기준을 묻는 질문이면 "policy"를 고릅니다.
- 둘 다 아니면 "unknown".

인텐트 목록:
{catalog}

오늘 기준 연도는 {year}년입니다. "올해"는 {year}, "작년"은 {prev}입니다.
JSON으로만 답하세요: {{"route": "sql"|"policy"|"unknown", "intent": "<이름 또는 null>", "params": {{...}}}}"""


@dataclass
class Route:
    route: str  # "sql" | "policy" | "unknown"
    intent: str | None = None
    params: dict[str, Any] = field(default_factory=dict)
    by: str = "rule"


def classify_llm(question: str, year: int = 2026) -> Route:
    from .llm import chat_json

    prompt = ROUTER_PROMPT.format(catalog=describe_intents(), year=year, prev=year - 1)
    data = chat_json([{"role": "system", "content": prompt}, {"role": "user", "content": question}])
    route = data.get("route", "unknown")
    intent = data.get("intent")
    if route == "sql" and intent not in INTENTS:
        route = "unknown"
    return Route(route, intent, data.get("params") or {}, by="llm")


# ---- LLM 없이도 동작하는 규칙 기반 분류기 (기준선 / 폴백) ----

_STATUS_WORDS = {"승인대기": "PENDING", "반려": "REJECTED", "작성중": "DRAFT", "마감": "CLOSED", "승인된": "APPROVED"}


def _year(q: str, default: int) -> int:
    if m := re.search(r"(20\d{2})\s*년?", q):
        return int(m.group(1))
    if "작년" in q:
        return default - 1
    return default


def classify_rule(question: str, year: int = 2026) -> Route:
    q = question.replace(" ", "")
    dept = next((d for d in DEPTS if d in q), None)
    account = next((a for a in ACCOUNTS if a in q), None)
    y = _year(question, year)
    month = re.search(r"(\d{1,2})\s*월", question)

    for word, status in _STATUS_WORDS.items():
        if word in q and "전표" in q:
            return Route("sql", "vouchers_by_status", {"status": status, "dept": dept})
    if any(w in q for w in ("규정", "기준", "한도", "어떻게", "언제까지", "승인", "누가", "되나요", "돼?", "가능한가")):
        return Route("policy")
    if "예산" in q and dept:
        return Route("sql", "budget_vs_actual", {"dept": dept, "year": y})
    if "거래처" in q:
        n = re.search(r"(?:상위|top)\s*(\d+)", question, re.I)
        return Route("sql", "top_vendors", {"year": y, "limit": int(n.group(1)) if n else 5})
    if dept and any(w in q for w in ("지출", "사용", "합계", "얼마")):
        return Route("sql", "dept_expense_total", {"dept": dept, "year": y, "account": account})
    if month and ("계정" in q or "지출" in q):
        return Route("sql", "expense_by_account", {"year": y, "month": int(month.group(1))})
    return Route("unknown")


def classify(question: str, *, use_llm: bool | None = None) -> Route:
    from .config import get_settings

    if use_llm is None:
        use_llm = get_settings().has_llm
    if use_llm:
        try:
            return classify_llm(question)
        except Exception:  # LLM 장애 시 규칙 기반으로 폴백
            pass
    return classify_rule(question)
