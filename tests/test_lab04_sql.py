"""Lab 04 채점: uv run pytest tests/test_lab04_sql.py -v"""

import pytest

from raglab.router import classify_rule
from raglab.sql_tools import INTENTS, InvalidParams, run_intent, validate

BUDGET = INTENTS["budget_vs_actual"]
DEPT_TOTAL = INTENTS["dept_expense_total"]
TOP = INTENTS["top_vendors"]
MONTHLY = INTENTS["expense_by_account"]


class TestValidate:
    def test_type_conversion(self):
        assert validate(BUDGET, {"dept": "개발팀", "year": "2026"}) == {"dept": "개발팀", "year": 2026}

    def test_optional_becomes_none(self):
        assert validate(DEPT_TOTAL, {"dept": "인사팀", "year": 2025})["account"] is None

    def test_default_applied(self):
        assert validate(TOP, {"year": 2025})["limit"] == 5

    def test_extra_keys_dropped(self):
        assert "hack" not in validate(BUDGET, {"dept": "개발팀", "year": 2026, "hack": "1"})

    @pytest.mark.parametrize(
        "intent, params",
        [
            (BUDGET, {"dept": "개발팀; DROP TABLE vouchers", "year": 2026}),  # 허용값 밖
            (BUDGET, {"dept": "개발팀"}),  # 필수값 누락
            (BUDGET, {"dept": "개발팀", "year": ""}),  # 빈 값
            (BUDGET, {"dept": "개발팀", "year": "작년"}),  # 타입 오류
            (MONTHLY, {"year": 2025, "month": 13}),  # 범위
            (TOP, {"year": 2025, "limit": 1000}),  # 범위
        ],
    )
    def test_rejects(self, intent, params):
        with pytest.raises(InvalidParams):
            validate(intent, params)


def test_run_intent_end_to_end():
    rows = run_intent("budget_vs_actual", {"dept": "개발팀", "year": 2026})
    assert rows and {"budget", "actual", "rate_pct"} <= rows[0].keys()


@pytest.mark.parametrize(
    "q, route, intent",
    [
        ("개발팀 올해 예산 대비 얼마나 썼어?", "sql", "budget_vs_actual"),
        ("2025년 3월 계정별 지출", "sql", "expense_by_account"),
        ("영업팀 승인대기 전표 보여줘", "sql", "vouchers_by_status"),
        ("접대비 한도가 얼마야?", "policy", None),
        ("500만 원짜리 전표는 누가 승인해?", "policy", None),
        ("오늘 날씨 어때?", "unknown", None),
    ],
)
def test_rule_router(q, route, intent):
    r = classify_rule(q)
    assert (r.route, r.intent) == (route, intent)
