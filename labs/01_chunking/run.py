"""Lab 01. 청킹 전략 비교: uv run python labs/01_chunking/run.py"""

from raglab.chunking import load_policies
from raglab.config import POLICY_DIR

for strategy, kw in [("fixed", {"size": 120, "overlap": 20}), ("heading", {})]:
    chunks = load_policies(POLICY_DIR, strategy, **kw)
    print(f"\n===== {strategy} {kw}: {len(chunks)}개 청크 =====")
    for c in chunks[:5]:
        print(f"\n--- {c.id}\n{c.text}")

# TODO(과제 1): fixed의 size를 60, 300으로 바꿔 보고, 문장이 잘리는 청크를 찾아보세요.
# TODO(과제 2): by_heading에서 max_level=2로 바꾸면 '2.1 한도'와 '2.2 증빙'이 어떻게 합쳐지는지 보세요.
