"""Lab 01 채점: uv run pytest tests/test_lab01_chunking.py -v"""

import pytest

from raglab.chunking import by_heading, fixed_size

DOC = """# 규정

> 면책 문구

## 1. 접대비

### 1.1 한도

1회 50만 원.

### 1.2 증빙

3만 원 초과.
#### 세부

카드 영수증.

## 2. 출장비

일비 2만 5천 원.
"""


class TestFixedSize:
    def test_size_and_count(self):
        chunks = fixed_size("d", "가" * 100, size=40, overlap=10)
        assert len(chunks) == 4  # 시작 위치: 0, 30, 60, 90
        assert all(len(c.text) <= 40 for c in chunks)

    def test_overlap_is_shared(self):
        text = "".join(str(i % 10) for i in range(100))
        a, b = fixed_size("d", text, size=40, overlap=10)[:2]
        assert a.text[-10:] == b.text[:10]

    def test_ids_and_meta(self):
        c = fixed_size("doc", "abcdef", size=4, overlap=1)
        assert [x.id for x in c] == ["doc:0", "doc:1"]
        assert c[0].meta == {"doc": "doc", "section": ""}

    def test_blank_chunks_are_dropped(self):
        assert [c.text for c in fixed_size("d", "ab" + " " * 10, size=4, overlap=0)] == ["ab"]

    def test_invalid_overlap(self):
        with pytest.raises(ValueError):
            fixed_size("d", "x", size=10, overlap=10)


class TestByHeading:
    def test_section_paths(self):
        sections = [c.meta["section"] for c in by_heading("d", DOC)]
        assert sections == ["규정 > 1. 접대비 > 1.1 한도", "규정 > 1. 접대비 > 1.2 증빙", "규정 > 2. 출장비"]

    def test_text_has_path_prefix(self):
        first = by_heading("d", DOC)[0]
        assert first.text.startswith("[규정 > 1. 접대비 > 1.1 한도]\n")
        assert "1회 50만 원." in first.text

    def test_blockquote_removed(self):
        assert all("면책" not in c.text for c in by_heading("d", DOC))

    def test_deeper_heading_stays_in_body(self):
        proof = by_heading("d", DOC)[1]
        assert "#### 세부" in proof.text and "카드 영수증." in proof.text

    def test_id(self):
        assert by_heading("doc", DOC)[0].id == "doc#규정 > 1. 접대비 > 1.1 한도"

    def test_max_level_2_merges_subsections(self):
        chunks = by_heading("d", DOC, max_level=2)
        assert [c.meta["section"] for c in chunks] == ["규정 > 1. 접대비", "규정 > 2. 출장비"]
        assert "1회 50만 원." in chunks[0].text and "3만 원 초과." in chunks[0].text
