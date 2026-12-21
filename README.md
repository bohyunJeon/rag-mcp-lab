# rag-mcp-lab

가상 ERP 데이터(전표·예산·거래처 + 재무 규정 문서)로 **RAG와 MCP를 직접 만들어 보며** 익히는 실습 저장소입니다.
프레임워크(LangChain 등) 없이 핵심을 순수 Python으로 구현해, 각 단계에서 실제로 무슨 일이 일어나는지 볼 수 있게 했습니다.

> 데이터와 규정은 모두 학습용 가상입니다.

## 학습 방식: 빈칸 채우기

이 저장소의 `main` 브랜치는 **핵심 함수가 비어 있습니다**. 각 함수의 docstring에 요구사항·힌트·생각해 볼 질문이 있고,
랩마다 채점용 테스트가 있습니다. 직접 구현해서 테스트를 통과시키는 방식으로 진행합니다.

```bash
uv run pytest tests/test_lab01_chunking.py -v   # 처음엔 전부 실패(NotImplementedError)
# src/raglab/chunking.py 의 TODO(Lab 01-1), TODO(Lab 01-2) 구현
uv run pytest tests/test_lab01_chunking.py -v   # 통과하면 labs/01_chunking/run.py로 결과 관찰
```

| Lab | 구현할 곳 | 채점 |
|---|---|---|
| 01 | `chunking.py` — `fixed_size`, `by_heading` | `tests/test_lab01_chunking.py` |
| 02 | `vectorstore.py` — `VectorStore.search` / `retriever.py` — `BM25.search`, `rrf` | `tests/test_lab02_search.py` |
| 03 | `rag.py` — `build_messages` | `tests/test_lab03_prompt.py` |
| 04 | `sql_tools.py` — `validate` | `tests/test_lab04_sql.py` |
| 05 | `evaluate.py` — `evaluate` | `tests/test_lab05_eval.py` |
| 06 | `mcp_server.py` — `search_policy`, `query_erp` | `tests/test_lab06_mcp.py` |
| 07 | (구현 없음) 완성된 에이전트 루프를 읽고 실험 | — |

**이 저장소의 main은 빈칸을 직접 채운 학습 기록입니다.** 커밋 하나가 랩 하나입니다. 처음부터 직접 풀어 보려면 빈칸 버전(첫 커밋)에서 시작하세요.
```bash
git switch -c my-practice $(git rev-list --max-parents=0 HEAD)   # 빈칸 버전으로 새 브랜치
git log --oneline                                                # 랩별 커밋 확인 (main)
git show <커밋> -- src/raglab/chunking.py                         # 막히면 해당 랩 커밋만 보기
```

**랩을 마치면** 배운 것을 3줄로 적어 두세요. 그대로 기술위키 초안이 됩니다.

## 무엇을 배우나

| Lab | 주제 | 핵심 질문 | API 키 |
|---|---|---|---|
| [01](labs/01_chunking) | 청킹 | 문서를 어떤 단위로 자를까? | 불필요 |
| [02](labs/02_embedding_search) | 임베딩·벡터/키워드/하이브리드 검색 | 벡터 검색은 언제 강하고 언제 약한가? | 선택 |
| [03](labs/03_rag_generation) | RAG 생성 | 근거만으로 답하고 출처를 달게 하려면? | 답변 생성 시 |
| [04](labs/04_hybrid_router) | 하이브리드 라우터 | 정형 데이터는 SQL, 비정형은 RAG — 어떻게 나누나? | 선택 |
| [05](labs/05_evaluation) | RAG 평가 | "좋아졌다"를 숫자로 (Recall@k, MRR) | 선택 |
| [06](labs/06_mcp_server) | MCP 서버 | 내 도구를 모든 LLM 앱에 표준으로 노출하려면? | 불필요 |
| [07](labs/07_mcp_agent) | MCP 클라이언트 + 에이전트 | LLM이 도구를 스스로 고르는 루프 | 필요 |

## 구조

```
src/raglab/
  chunking.py      고정 길이 / 제목 기반 청킹
  embeddings.py    OpenAI 호환 API 임베딩 + 오프라인 해시 임베딩
  vectorstore.py   numpy 벡터 저장소 (코사인 유사도, 저장/불러오기)
  retriever.py     BM25 키워드 검색 + RRF 하이브리드
  rag.py           프롬프트 구성 + 답변 생성
  sql_tools.py     인텐트별 SQL 템플릿 + 파라미터 검증
  router.py        질문 라우팅 (규칙 기반 / LLM JSON 분류)
  evaluate.py      Recall@k, MRR
  mcp_server.py    MCP 서버 (tools / resources / prompts, mcp SDK 2.x)
  mcp_agent.py     MCP 클라이언트 + tool calling 에이전트 루프
  erp_db.py        가상 ERP SQLite 생성 (시드 고정)
data/policies/     재무 규정 Markdown 3종
data/eval/         검색 평가용 골든 셋
labs/              단계별 실습 스크립트와 설명
tests/             랩별 채점 테스트 (API 키 없이 실행)
```

## 시작하기

```bash
# uv 설치: https://docs.astral.sh/uv/  (macOS: brew install uv)
uv sync
uv run python -m raglab.erp_db          # data/erp.db 생성
uv run pytest tests/test_lab01_chunking.py -v   # 실습 시작 (처음엔 실패가 정상)
```

### LLM 연결 (선택)
`.env.example`을 `.env`로 복사하고 값을 채웁니다. **OpenAI 호환 API**라면 무엇이든 됩니다.

| 백엔드 | `LLM_BASE_URL` | 비고 |
|---|---|---|
| OpenAI | `https://api.openai.com/v1` | |
| vLLM (내부망) | `http://<서버>:8000/v1` | `vllm serve Qwen/Qwen2.5-7B-Instruct --enable-auto-tool-choice --tool-call-parser hermes` |
| Ollama (로컬) | `http://localhost:11434/v1` | API 키는 아무 값 |

API 키가 없으면 임베딩은 해시 임베딩으로, 라우터는 규칙 기반으로 자동 전환되어 Lab 01·02·04·05·06은 키 없이 진행할 수 있습니다.

## 설계 원칙
- **데이터 특성에 맞는 검색**: 수치는 검증된 SQL, 규정은 하이브리드 검색. 벡터 검색이 늘 정답은 아니다.
- **LLM 출력은 입력값처럼 검증**: 인텐트·파라미터는 허용값·타입·범위를 검사한 뒤에만 실행한다.
- **측정 가능하게**: 골든 셋과 품질 기준선 테스트로 변경 전후를 비교한다.
- **모델·배포 환경 독립**: OpenAI 호환 API 하나로 외부 API와 내부망 LLM을 같은 코드로 지원한다.

## 다음 단계 아이디어
- 벡터 저장소를 pgvector로 교체
- 규정 간 관계(조항 → 승인권자 → 금액 구간)를 지식그래프로 모델링해 Graph RAG 실험
- 생성 품질 평가(LLM-as-judge, RAGAS)
- MCP 서버를 streamable-http로 원격 배포하고 인증 붙이기

## 학습 노트
랩별로 측정한 결과와 트러블슈팅을 한 편으로 정리했습니다.
- [RAG·MCP를 직접 구현하며 측정한 것들 — 청킹부터 Agent 루프까지](https://app.notion.com/p/RAG-MCP-Agent-43d893f142f48105aaabc1c739079cb1)
