"""학습용 가상 ERP 데이터베이스(SQLite) 생성.

시드가 고정돼 있어 누가 실행해도 같은 데이터가 나온다.
"""

from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from .config import DB_PATH

SCHEMA = """
CREATE TABLE departments (code TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE accounts    (code TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE vendors     (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE vouchers (
    id          INTEGER PRIMARY KEY,
    voucher_date TEXT NOT NULL,          -- YYYY-MM-DD
    dept_code   TEXT NOT NULL REFERENCES departments(code),
    account_code TEXT NOT NULL REFERENCES accounts(code),
    vendor_id   INTEGER REFERENCES vendors(id),
    amount      INTEGER NOT NULL,        -- 원
    memo        TEXT,
    status      TEXT NOT NULL CHECK (status IN ('DRAFT','PENDING','APPROVED','REJECTED','CLOSED'))
);
CREATE TABLE budgets (
    dept_code TEXT NOT NULL REFERENCES departments(code),
    year      INTEGER NOT NULL,
    amount    INTEGER NOT NULL,
    PRIMARY KEY (dept_code, year)
);
"""

DEPARTMENTS = [("D10", "영업팀"), ("D20", "개발팀"), ("D30", "재무팀"), ("D40", "인사팀")]
ACCOUNTS = [
    ("813", "접대비"),
    ("812", "여비교통비"),
    ("830", "소모품비"),
    ("831", "지급수수료"),
    ("825", "교육훈련비"),
]
VENDORS = ["한빛식당", "KTX", "오피스몰", "클라우드원", "러닝코리아", "카페소담", "AWS코리아", "호텔누리"]
ACCOUNT_RANGE = {  # 계정별 금액 범위
    "813": (30_000, 600_000),
    "812": (20_000, 300_000),
    "830": (5_000, 900_000),
    "831": (10_000, 3_000_000),
    "825": (100_000, 1_500_000),
}


def create_db(path: Path = DB_PATH, *, n_vouchers: int = 600, seed: int = 42) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    rng = random.Random(seed)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO departments VALUES (?,?)", DEPARTMENTS)
    con.executemany("INSERT INTO accounts VALUES (?,?)", ACCOUNTS)
    con.executemany("INSERT INTO vendors(name) VALUES (?)", [(v,) for v in VENDORS])

    start = date(2025, 1, 1)
    statuses = ["APPROVED"] * 6 + ["CLOSED"] * 3 + ["PENDING", "DRAFT", "REJECTED"]
    rows = []
    for i in range(n_vouchers):
        d = start + timedelta(days=rng.randrange(0, 365 + 335))  # 2025-01 ~ 2026-11
        dept = rng.choice(DEPARTMENTS)[0]
        acc = rng.choice(ACCOUNTS)[0]
        lo, hi = ACCOUNT_RANGE[acc]
        amount = rng.randrange(lo, hi) // 1000 * 1000
        vendor = rng.randrange(1, len(VENDORS) + 1)
        rows.append((i + 1, d.isoformat(), dept, acc, vendor, amount, f"샘플 전표 {i + 1}", rng.choice(statuses)))
    con.executemany("INSERT INTO vouchers VALUES (?,?,?,?,?,?,?,?)", rows)

    budgets = [(code, y, rng.randrange(30, 80) * 1_000_000) for code, _ in DEPARTMENTS for y in (2025, 2026)]
    con.executemany("INSERT INTO budgets VALUES (?,?,?)", budgets)
    con.commit()
    con.close()
    return path


def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    if not path.exists():
        create_db(path)
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)  # 읽기 전용
    con.row_factory = sqlite3.Row
    return con


if __name__ == "__main__":
    print(f"created {create_db()}")
