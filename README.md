# Alarm Investigation and Procedure Guidance Copilot

**Assigned use case:** Senior Software Engineer – Copilot Integration Assignment — Alarm Investigation and Procedure Guidance Copilot.

This repository implements one integrated vertical slice: a candidate-built Alarm Management API simulator, a working MCP server and MCP client, document RAG, an LLM answer composer and a Streamlit GUI. MCP provides structured alarm evidence; RAG provides procedure evidence; the orchestrator combines both in one investigation response.

> **Safety and data note:** Plant assets, alarms and procedure documents in this repository are synthetic demonstration data. This is decision support, not a control system or an approved operating procedure. Never use its output to operate real equipment.

## Main capabilities

- Alarm Management API simulator following the supplied Postman contract, including asset search/metadata, alarm list/detail, summary, trends, correlation, flood analysis, rationalization candidates, priority scoring, operator recommendations, calculation-code endpoints and KPI definitions.
- Candidate-developed MCP server exposing asset search, metadata, alarm retrieval, summary, trends, correlation, priority scoring and operator recommendations.
- MCP client runtime tool discovery and multi-step chaining. The copilot accesses the Alarm API through MCP, not through direct API calls.
- Document RAG over a synthetic BFP-101 operating procedure, troubleshooting guide and global alarm philosophy. It uses Sentence Transformers, ChromaDB, asset/global metadata filters and source citations.
- Streamlit chat GUI with recent conversation context, alarm metrics, structured findings, API recommendations, document citations, warnings and an expandable MCP execution trace.
- Configurable OpenAI-compatible LLM provider: Groq by default, with xAI and OpenAI alternatives. A deterministic evidence-summary fallback keeps local smoke tests available when no valid LLM key is configured.
- Bearer-token configuration, timeout/retry, trace metadata propagation, error mapping and automated tests.

## Technology stack

Python 3.11+, FastAPI, Streamlit, MCP Python SDK (Streamable HTTP), httpx, Pydantic Settings, Sentence Transformers (`all-MiniLM-L6-v2`), ChromaDB, OpenAI-compatible Python SDK, pytest and Docker Compose.

## Architecture

See [`docs/architecture.md`](docs/architecture.md) and [`docs/architecture-diagram.png`](docs/architecture-diagram.png). Example retrieved passages and citation metadata are in [`docs/example-retrieval.md`](docs/example-retrieval.md). The request path is:

`Streamlit GUI → FastAPI → Copilot Orchestrator → MCP Client → MCP Server → Alarm API Simulator`

In parallel, the orchestrator uses:

`User question + resolved asset → RAG Retriever → ChromaDB → cited procedure passages`

The answer composer combines MCP results and RAG passages, then returns the answer, citations, warnings and tool trace. See the [MCP tool catalog](docs/mcp-tool-catalog.md), [RAG design](docs/rag-design.md), [API integration](docs/api-integration.md), [design decisions](docs/design-decisions.md) and [known limitations](docs/known-limitations.md).

## Requirements

- Docker Desktop with Docker Compose, or Python 3.11+ for local development.
- Internet access on first RAG ingestion to download `sentence-transformers/all-MiniLM-L6-v2`.
- A Groq API key for live LLM-generated answers. The default model is `openai/gpt-oss-120b`. `LLM_PROVIDER`, `LLM_MODEL` and `LLM_API_KEY` are configurable. xAI and OpenAI are supported alternatives with provider-specific model IDs.
- Do not commit `.env`, keys or tokens. Only `.env.example` is committed.

## Quick start — Docker Compose

Run from the repository root.

1. Create the local environment file:

   **PowerShell:**

   ```powershell
   Copy-Item .env.example .env
   ```

   **macOS/Linux:**

   ```bash
   cp .env.example .env
   ```

2. Add your Groq key to `LLM_API_KEY` in `.env`. Keep the value private. The default values are `LLM_PROVIDER=groq` and `LLM_MODEL=openai/gpt-oss-120b`.

3. Build and start all services:

   ```bash
   docker compose up --build -d
   ```

4. Build/update the local RAG index. The first run downloads the embedding model:

   ```bash
   docker compose exec copilot-backend python scripts/ingest_documents.py
   ```

   Expected output for the included corpus: `Ingested 14 chunks from /app/rag/documents`.

5. Check services and open the GUI:

   ```bash
   docker compose ps
   ```

   - GUI: http://localhost:8501
   - Alarm API health: http://localhost:8000/health
   - Copilot backend health: http://localhost:8080/health
   - MCP Streamable HTTP: http://localhost:9000/mcp

To stop services while preserving the vector index:

```bash

docker compose down
```

To remove the persistent vector index as well:

```bash
docker compose down -v
```

`down -v` deletes the ChromaDB volume. Re-run the ingestion command after using it.

## Configuration

| Variable | Purpose | Default in `.env.example` |
|---|---|---|
| `ALARM_API_BASE_URL` | Alarm simulator URL used in local configuration | `http://alarm-api:8000` |
| `ALARM_API_TOKEN` | Simulator/MCP bearer token | `local-dev-token` |
| `MCP_SERVER_URL` | MCP Streamable HTTP endpoint | `http://alarm-mcp:9000/mcp` |
| `LLM_PROVIDER` | `groq`, `xai` or `openai` | `groq` |
| `LLM_API_KEY` | API key for selected provider | empty |
| `LLM_MODEL` | Provider-specific model ID | `openai/gpt-oss-120b` |
| `VECTOR_STORE_URL` | ChromaDB persistence directory | `/data/chroma` in Compose |
| `DOCUMENT_PATH` | Source Markdown document directory | `/app/rag/documents` in Compose |
| `CLIENT_ID` | Copilot client identifier | `alarm-copilot` |
| `LOG_LEVEL` | Application log level | `INFO` |

## MCP server — independent startup

The MCP server can be run independently after the Alarm API simulator is reachable:

```bash
python mcp-servers/alarm-management/server.py
```

Set `ALARM_API_BASE_URL` and `ALARM_API_TOKEN` in the environment first. The MCP server exposes the tools documented in [`docs/mcp-tool-catalog.md`](docs/mcp-tool-catalog.md). The orchestration layer discovers them at runtime with `list_tools()`.

## Local development (without Docker)

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -e '.[dev]'
```

Create `.env` from `.env.example`, then run each process in a separate terminal from the repository root:

```bash
# Terminal 1 — Alarm API simulator
uvicorn apps.backend.alarm_simulator:app --reload --port 8000

# Terminal 2 — MCP server
python mcp-servers/alarm-management/server.py

# Terminal 3 — ingest documents, then start backend
python scripts/ingest_documents.py
uvicorn apps.backend.main:app --reload --port 8080

# Terminal 4 — GUI
streamlit run apps/frontend/streamlit_app.py
```

For local processes, set `ALARM_API_BASE_URL=http://localhost:8000` and `MCP_SERVER_URL=http://localhost:9000/mcp` in `.env`. The example file already uses local `VECTOR_STORE_URL=./.chroma` and `DOCUMENT_PATH=./rag/documents`. Docker Compose overrides the vector/document paths inside containers to `/data/chroma` and `/app/rag/documents`.

## Mandatory acceptance scenario

Use this prompt in the GUI (asset: **Boiler Feed Pump 101**, lookback: **90 days**):

> Investigate recurring high-severity alarms for Boiler Feed Pump 101 over the last 90 days. Identify recurring alarm patterns and likely contributing factors. Retrieve the relevant operating procedure and alarm philosophy documents. Provide recommended actions with supporting evidence and document citations. Clearly distinguish observed facts from potential causes.

Expected workflow:

1. MCP discovers tools and resolves the asset name to `BFP-101`.
2. MCP retrieves asset metadata/related assets and alarm history, following pagination.
3. MCP runs summary and correlation, then priority scoring and operator recommendations for a representative high/critical alarm.
4. RAG retrieves BFP-101 procedure/troubleshooting passages and relevant `GLOBAL` alarm-philosophy passages.
5. The answer combines structured alarm evidence and document evidence, compares API recommendations with procedure support, and cites filename/chunk IDs.
6. The GUI shows metrics, citations and the MCP execution trace.

The simulator is synthetic. Its 90-day window is evaluated against alarm timestamps generated relative to simulator startup.

## Run tests

Run the offline/unit/integration suite:

```bash
pytest -v
```

Run the live MCP + RAG acceptance test after Docker services are running and documents have been ingested:

**PowerShell:**

```powershell
$env:RUN_LIVE_E2E = "1"
.\.venv\Scripts\python.exe -m pytest -v
```

**macOS/Linux:**

```bash
RUN_LIVE_E2E=1 pytest -v
```

The live test calls the backend at `http://localhost:8080/api/investigate` and verifies asset resolution, MCP trace, retrieved citations and alarm summary. The test is skipped by default when Compose/RAG are not running.

## Repository map

```text
apps/backend/                 FastAPI API, simulator and orchestration
apps/frontend/                Streamlit GUI
mcp-servers/alarm-management/ Candidate-developed MCP server
connectors/                   Alarm API HTTP connector
rag/documents/                 Synthetic SOPs and manuals
rag/retrieval/                 Chroma retrieval service
scripts/                       RAG ingestion command
postman/                       Supplied Postman API contract collections
tests/                         Unit, integration and E2E tests
docs/                          Architecture, MCP, RAG, API, limitations and interview guide
```

## Submission checklist

- [x] Implement the assigned Alarm Investigation and Procedure Guidance vertical slice.
- [x] Build and run the four Docker Compose services locally.
- [x] Ingest the included document corpus (14 chunks) into ChromaDB.
- [x] Execute the BFP-101 MCP + RAG acceptance scenario; see [`docs/validation-results.md`](docs/validation-results.md) and [`docs/evidence/live-acceptance-output.txt`](docs/evidence/live-acceptance-output.txt).
- [x] Run the final local test suite with `RUN_LIVE_E2E=1`: **34 passed, 0 failed, 0 skipped** (see `docs/evidence/pytest-34-passed.png`).
- [x] Generate fresh coverage report: 89% application-only coverage (95% including test files); see [`docs/coverage-report.txt`](docs/coverage-report.txt).
- [x] Create a GitHub repository and push the final source.
- [x] Create a feature branch and at least one pull request with summary, design decisions, screenshots and test evidence.
- [ ] Capture GUI screenshots (successful scenario, expanded MCP trace, RAG citations and one degraded/error case) under `docs/`.
- [x] Record a demo video of up to 10 minutes showing tool discovery, the BFP-101 MCP + RAG scenario, citations, trace and one failure/degraded case; add the video URL here before submission.

## Safety and limitations

The simulator and documents are synthetic; they are not approved plant procedures. RAG currently supports Markdown, paragraph chunking and vector retrieval only; there is no reranker or hybrid sparse search. Correlation/priority are demonstration heuristics, not validated process-safety analytics. The system has no equipment-control tools, ticketing integration, secondary MCP server, LangGraph or cloud deployment because these are outside the assigned vertical slice. See [`docs/known-limitations.md`](docs/known-limitations.md).


## Demo Video

**Alarm Investigation and Procedure Guidance Copilot — Demo (4 minutes)**

[Watch the project demo](https://drive.google.com/file/d/1nFy7Djz2qA0KDgzjeoask8tDP9wm0hFb/view?usp=sharing)

The silent walkthrough demonstrates:
- BFP-101 investigation over the 90-day window.
- MCP tool discovery and execution trace.
- Document RAG retrieval and citations.
- Groq-powered answer generation.
- Backend validation-error handling.

