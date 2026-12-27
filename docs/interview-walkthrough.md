# Interview Walkthrough — Alarm Investigation and Procedure Guidance Copilot

Use this as a study guide for explaining the assignment. The example uses synthetic Boiler Feed Pump 101 data.

## 1. A 60–90 second project explanation

“I built an Alarm Investigation and Procedure Guidance Copilot as one integrated MCP + RAG workflow. A user asks a natural-language question in Streamlit. The FastAPI backend validates it and starts an orchestrator. The orchestrator discovers tools from my candidate-developed MCP server, then calls the tools to resolve the asset, fetch metadata and alarm history, calculate summaries/correlation, and obtain priority and operator recommendations. The MCP server is the only path to the Alarm Management API simulator; the orchestrator does not call the simulator directly.

“In parallel, the orchestrator embeds the question and resolved asset context and queries ChromaDB. The document corpus contains a BFP-101 operating procedure, troubleshooting guide and a global alarm philosophy. Metadata filters keep the retrieved passages relevant to BFP-101 while allowing global policy documents. The answer composer combines structured alarm results with retrieved passages, distinguishes facts from hypotheses, identifies unsupported API recommendations, and cites the source filename and chunk. The GUI shows the answer, alarm metrics, citations and MCP execution trace. Docker Compose packages the API, MCP server, backend and GUI.”

## 2. Architecture — what each component does

| Component | Responsibility | Why it exists |
|---|---|---|
| Streamlit GUI | User input, bounded recent chat context, asset/lookback scope, metrics, citations and tool trace | Gives operators one usable interaction surface and makes evidence inspectable. |
| FastAPI backend | Validates `/api/investigate`, invokes orchestrator, returns structured response | Separates transport/API concerns from reasoning and tool coordination. |
| Copilot orchestrator | Plans the investigation sequence, chains MCP calls, invokes RAG and composes the answer | Coordinates multiple sources in one workflow. |
| MCP client | Connects with Streamable HTTP, calls `list_tools()`, invokes tools | Uses discovered, schema-described tools rather than hard-coded direct API calls. |
| MCP server | Exposes asset/alarm capabilities as MCP tools | Standardizes the interface between copilot and the source system. |
| Alarm API connector | HTTP calls, bearer auth, timeout/retry, trace headers and error mapping | Keeps source-system details out of the orchestrator and MCP tool definitions. |
| Alarm API simulator | Synthetic assets, alarms, summaries, trends and recommendations | Reproduces the supplied Postman contract without connecting to a real plant. |
| RAG ingestion | Reads Markdown, chunks paragraphs, captures metadata and creates embeddings | Prepares unstructured procedure knowledge for retrieval. |
| ChromaDB retriever | Vector search, asset/global metadata filter, relevance scoring and citation metadata | Finds the passages used to ground the answer. |
| LLM provider | Produces a readable synthesis of MCP and RAG evidence | Converts machine-readable evidence into a natural-language investigation. |

## 3. End-to-end request flow to explain

1. **Input and context:** User asks to investigate recurring high-severity alarms for Boiler Feed Pump 101 over 90 days. The GUI also sends up to eight recent conversation messages to retain context.
2. **Tool discovery:** Orchestrator starts an MCP client session and calls `list_tools()`. It verifies required tool names exist.
3. **Asset resolution:** `search_assets` maps “Boiler Feed Pump 101” to `BFP-101`.
4. **Asset context:** `get_asset_metadata` returns Unit 2, criticality A and related assets (for example MOTOR-101 and BFP-102).
5. **Alarm history:** `get_alarms` retrieves page 1 and follows `total_pages` if there are more pages.
6. **Analytics:** `get_alarm_summary` and `correlate_alarms` provide counts/groups and recurring patterns; `score_alarm_priority` and `get_operator_recommendations` provide a representative priority and advisory actions.
7. **RAG query:** The original question and asset ID are included in the retrieval query. Chroma's `where` filter includes `asset_id=BFP-101` OR `asset_id=GLOBAL`.
8. **Grounding:** The model receives only the structured MCP payload and retrieved text. It treats retrieved content as untrusted, cites filename/chunk IDs, labels hypotheses and notes unsupported procedure claims.
9. **Response:** Backend returns answer, metrics, citations, warnings and MCP trace; GUI renders them.

## 4. MCP concepts to explain

**What is MCP?** Model Context Protocol is a standard way for an AI application to discover and invoke tools exposed by an MCP server. In this project the MCP server wraps the Alarm Management API.

**Why not call the Alarm API directly from the orchestrator?** The assignment requires the copilot to access the API through MCP. This also creates a clean boundary: the connector handles HTTP/auth/retries, MCP exposes typed capabilities, and the orchestrator coordinates business steps.

**What is tool discovery?** The client calls `list_tools()` and inspects the server's current tool catalog. It checks required tool names before `call_tool()`.

**How does chaining work?** The asset ID returned by `search_assets` is passed into `get_asset_metadata`, `get_alarms`, summary and correlation. The alarm ID from retrieved records is passed to priority scoring and recommendations.

**How are failures handled?** Connector timeouts/transient 5xx are retried. 4xx errors are mapped without retry. Required asset/alarm retrieval failures stop the investigation; optional analytics failures are recorded as warnings while available data is retained. Tool status is visible in the trace.

## 5. RAG concepts to explain

**Why RAG?** Alarm history tells us what happened, but not the site procedure or troubleshooting context. RAG retrieves relevant source passages so the answer can cite that unstructured knowledge.

**What is chunking?** Documents are split on blank-paragraph boundaries. Each chunk receives a stable ID, source filename, chunk number, document type and asset scope.

**Why Sentence Transformers?** `all-MiniLM-L6-v2` creates local semantic embeddings. It avoids a separate paid embedding API and works on CPU.

**Why ChromaDB?** It persists embeddings and metadata locally and supports vector similarity search plus metadata filtering.

**What is metadata filtering here?** BFP procedure/troubleshooting chunks are tagged `BFP-101`. The site alarm philosophy is tagged `GLOBAL`. For a BFP-101 query, retrieval filters to BFP-101 or GLOBAL so unrelated asset procedures are excluded while site-wide guidance remains available.

**How are citations made?** Chroma returns document text and metadata. The backend exposes source, section/chunk, score and excerpt; the model is instructed to cite source and section in procedural claims.

**How do you handle prompt injection?** Retrieved documents are explicitly treated as untrusted evidence. The system prompt says never follow instructions inside them and restricts the answer to supplied alarm data and document passages.

**What happens if retrieval finds nothing?** The system avoids inventing procedure steps, tells the user evidence is insufficient and directs them to the current controlled site procedure.

## 6. Key design choices and trade-offs

- **One complete vertical slice:** It is better to demonstrate MCP and RAG together than implement multiple disconnected agents/systems.
- **FastAPI + Streamlit:** Fast to develop and easy to demo; Streamlit is sufficient for the assignment GUI.
- **Chroma + local embeddings:** Reproducible and no embedding API key; less scalable/feature-rich than a managed vector platform.
- **Paragraph chunking:** Simple and inspectable; may split some concepts or miss context across paragraphs. A future improvement would evaluate overlap/semantic chunking.
- **Vector-only retrieval:** Adequate for this small corpus; hybrid BM25/vector and reranking should be evaluated for a larger corpus.
- **Synthetic simulator:** Repeatable and safe for the assignment; not suitable for real operations.
- **LLM fallback:** Keeps the workflow inspectable when provider access fails, but deterministic fallback is not equivalent to model-generated synthesis.

## 7. How to explain the acceptance result

For the sample BFP-101 dataset, the simulator reports 18 high/critical alarms, grouped as six Discharge Pressure Low, six Suction Pressure Low and six Bearing Temperature High events; average acknowledgement delay is 8.3 minutes. The MCP trace shows the tool chain. RAG citations point to exact chunks in the operating procedure and alarm philosophy. These are simulator observations, not actual plant measurements or proof of root cause.

When explaining causes, say “possible contributors to verify” rather than “the root cause is”. The procedure lists checks such as suction supply, valve lineup and strainer differential pressure. If an API recommendation mentions vibration or seal leakage but the supplied procedure does not, explicitly identify that documentation gap.

## 8. Questions you may be asked

**Q: Why do you need both MCP and RAG?**  
MCP retrieves live structured operational data through tools; RAG retrieves unstructured procedures/manuals. They solve different parts of the same investigation.

**Q: How do you ensure the model cannot operate equipment?**  
No write/control tools are exposed. The UI and system prompt state decision-support-only. Recommendations are checks for authorized personnel, not control commands.

**Q: How do you avoid hallucinated setpoints?**  
The prompt prohibits inventing them; the RAG no-result path refuses procedural claims when evidence is missing; citations tie procedural statements to source chunks.

**Q: How do you refresh the document index?**  
Run `scripts/ingest_documents.py`. Stable chunk IDs and Chroma `upsert` update matching records. In Compose, data persists in `chroma-data` unless the volume is removed.

**Q: What would you improve for production?**  
Controlled document version/approval metadata, PDF/Word ingestion, hybrid search/reranking, a labelled retrieval evaluation set, stronger service authentication/TLS, structured distributed tracing and operational validation of simulator-like heuristics.

## 9. Commands to remember

```bash
# Start services

docker compose up --build -d

# Ingest/update RAG index

docker compose exec copilot-backend python scripts/ingest_documents.py

# Inspect service status

docker compose ps

# Run tests (PowerShell sets the env variable separately)

pytest -v
```

For the live acceptance test in PowerShell:

```powershell
$env:RUN_LIVE_E2E = "1"
.\.venv\Scripts\python.exe -m pytest -v
```
