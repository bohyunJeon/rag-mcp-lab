"""인텐트별로 미리 작성해 둔 SQL 템플릿.

LLM은 SQL을 직접 만들지 않는다. 인텐트와 파라미터만 고르고, 실행은 검증된 템플릿이 한다.
→ 의도하지 않은 쿼리(DROP, 다른 테이블 조회)가 실행될 여지가 없다.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Any

from .erp_db import connect


@dataclass(frozen=True)
class Param:
    name: str
    type: type
    description: str
    required: bool = True
    choices: tuple[Any, ...] | None = None


@dataclass(frozen=True)
class Intent:
    name: str
    description: str
    sql: str
    params: tuple[Param, ...] = field(default_factory=tuple)
    note: str = ""  # 집계 기준 등 결과와 함께 LLM에게 알려야 할 업무 규칙


DEPTS = ("영업팀", "개발팀", "재무팀", "인사팀")
ACCOUNTS = ("접대비", "여비교통비", "소모품비", "지급수수료", "교육훈련비")
STATUSES = ("DRAFT", "PENDING", "APPROVED", "REJECTED", "CLOSED")
YEAR = Param("year", int, "연도 (예: 2026)")
MONTH = Param("month", int, "월 1~12")
APPROVED_ONLY = "승인(APPROVED)·마감(CLOSED) 전표만 집계했으며 작성중·승인대기·반려 전표는 제외된 금액입니다."

INTENTS: dict[str, Intent] = {
    i.name: i
    for i in [
        Intent(
            "expense_by_account",
            "특정 연·월의 계정과목별 지출 합계",
            """SELECT a.name AS account, SUM(v.amount) AS total, COUNT(*) AS cnt
               FROM vouchers v JOIN accounts a ON a.code = v.account_code
               WHERE strftime('%Y', v.voucher_date) = printf('%04d', :year)
                 AND strftime('%m', v.voucher_date) = printf('%02d', :month)
                 AND v.status IN ('APPROVED','CLOSED')
               GROUP BY a.name ORDER BY total DESC""",
            (YEAR, MONTH),
            note=APPROVED_ONLY,
        ),
        Intent(
            "dept_expense_total",
            "부서의 연간 지출 합계(계정과목 선택 가능)",
            """SELECT d.name AS dept, SUM(v.amount) AS total, COUNT(*) AS cnt
               FROM vouchers v JOIN departments d ON d.code = v.dept_code
               JOIN accounts a ON a.code = v.account_code
               WHERE d.name = :dept AND strftime('%Y', v.voucher_date) = printf('%04d', :year)
                 AND (:account IS NULL OR a.name = :account)
                 AND v.status IN ('APPROVED','CLOSED')""",
            (
                Param("dept", str, "부서명", choices=DEPTS),
                YEAR,
                Param("account", str, "계정과목명", required=False, choices=ACCOUNTS),
            ),
            note=APPROVED_ONLY,
        ),
        Intent(
            "top_vendors",
            "연간 거래 금액 상위 거래처",
            """SELECT ve.name AS vendor, SUM(v.amount) AS total
               FROM vouchers v JOIN vendors ve ON ve.id = v.vendor_id
               WHERE strftime('%Y', v.voucher_date) = printf('%04d', :year)
                 AND v.status IN ('APPROVED','CLOSED')
               GROUP BY ve.name ORDER BY total DESC LIMIT :limit""",
            (YEAR, Param("limit", int, "개수 (기본 5)", required=False)),
            note=APPROVED_ONLY,
        ),
        Intent(
            "vouchers_by_status",
            "상태별 전표 목록(승인대기 등)",
            """SELECT v.id, v.voucher_date, d.name AS dept, a.name AS account, v.amount
               FROM vouchers v JOIN departments d ON d.code = v.dept_code
               JOIN accounts a ON a.code = v.account_code
               WHERE v.status = :status AND (:dept IS NULL OR d.name = :dept)
               ORDER BY v.voucher_date DESC LIMIT 20""",
            (
                Param("status", str, "전표 상태", choices=STATUSES),
                Param("dept", str, "부서명", required=False, choices=DEPTS),
            ),
        ),
        Intent(
            "budget_vs_actual",
            "부서의 연간 예산 대비 실적(집행률). 승인·마감 전표만 집계하며 승인대기는 제외",
            """SELECT d.name AS dept, b.amount AS budget,
                      COALESCE(SUM(v.amount), 0) AS actual,
                      ROUND(100.0 * COALESCE(SUM(v.amount), 0) / b.amount, 1) AS rate_pct
               FROM budgets b JOIN departments d ON d.code = b.dept_code
               LEFT JOIN vouchers v ON v.dept_code = b.dept_code
                    AND strftime('%Y', v.voucher_date) = printf('%04d', b.year)
                    AND v.status IN ('APPROVED','CLOSED')
               WHERE d.name = :dept AND b.year = :year
               GROUP BY d.name, b.amount""",
            (Param("dept", str, "부서명", choices=DEPTS), YEAR),
            note=APPROVED_ONLY,
        ),
    ]
}

DEFAULTS = {"limit": 5}


class InvalidParams(ValueError):
    pass


def validate(intent: Intent, params: dict[str, Any]) -> dict[str, Any]:
    """[Lab 04] LLM이 뽑은 파라미터를 그대로 믿지 않는다: 검사해서 깨끗한 dict를 돌려준다.

    intent.params의 각 Param p에 대해:
    - 값 = params.get(p.name), 없으면 DEFAULTS.get(p.name)
    - 값이 None 또는 ""이면: p.required면 InvalidParams, 아니면 None으로 채운다
    - p.type(값)으로 변환, 실패하면 InvalidParams   (예: int("작년") → 실패)
    - p.choices가 있으면 그 안에 있어야 한다       (예: "개발팀; DROP TABLE ..." → 거부)
    - month는 1~12, limit은 1~50
    - intent.params에 없는 키는 결과에 넣지 않는다
    질문: SQL은 이미 :name 바인딩을 쓰는데 왜 여기서 또 검사할까요?
    """

    clean: dict[str, Any] = {}
    
    for p in intent.params:                                  # 2번: 정의 기준 (화이트리스트)
        v = params.get(p.name, DEFAULTS.get(p.name))         # 기본값 채우기
        if v is None or v == "":                             # 빈 값 체크
            if p.required:
                raise InvalidParams(f"{p.name}: 필수값이 없습니다 ({p.description})")
            clean[p.name] = None
            continue
        try:
            v = p.type(v)                                    # 타입 변환
        except (TypeError, ValueError):
            raise InvalidParams(f"{p.name}: {p.type.__name__} 타입이어야 합니다 (받은 값: {v!r})")
        if p.choices and v not in p.choices:                 # 허용값
            raise InvalidParams(f"{p.name}: {list(p.choices)} 중 하나여야 합니다 (받은 값: {v!r})")
        if p.name == "month" and not 1 <= v <= 12:           # 범위
            raise InvalidParams("month: 1~12여야 합니다")
        if p.name == "limit" and not 1 <= v <= 50:
            raise InvalidParams("limit: 1~50이어야 합니다")
        clean[p.name] = v

    return clean


def run_intent(name: str, params: dict[str, Any], con: sqlite3.Connection | None = None) -> list[dict[str, Any]]:
    if name not in INTENTS:
        raise InvalidParams(f"알 수 없는 인텐트: {name}. 가능: {list(INTENTS)}")
    intent = INTENTS[name]
    clean = validate(intent, params)
    own = con is None
    con = con or connect()
    try:
        return [dict(r) for r in con.execute(intent.sql, clean).fetchall()]
    finally:
        if own:
            con.close()


def describe_intents() -> str:
    """LLM 프롬프트에 넣을 인텐트 카탈로그."""
    lines = []
    for i in INTENTS.values():
        ps = ", ".join(
            f"{p.name}{'' if p.required else '?'}: {p.description}" + (f" {list(p.choices)}" if p.choices else "")
            for p in i.params
        )
        lines.append(f"- {i.name}: {i.description} | params: {ps}")
    return "\n".join(lines)
