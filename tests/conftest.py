import os

import pytest

# 테스트는 API 키 없이 돌아가야 한다
os.environ["EMBED_BACKEND"] = "local"
os.environ["LLM_API_KEY"] = ""


@pytest.fixture(scope="session", autouse=True)
def erp_db():
    from raglab.erp_db import create_db

    create_db()
