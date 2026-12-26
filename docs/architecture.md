# Architecture — Alarm Investigation and Procedure Guidance Copilot

## Context and boundaries

The application is a decision-support copilot. The Alarm Management API simulator is the source of structured asset/alarm data. The candidate-developed MCP server wraps that API. The FastAPI copilot backend acts as an MCP client: it discovers tools at runtime and invokes them with typed arguments. The orchestration layer does not call the Alarm API directly.

A separate RAG path ingests the sample operating procedure, troubleshooting guide and alarm philosophy, chunks the text, captures source/asset metadata, generates local embeddings and persists them in ChromaDB. The same investigation request combines MCP alarm evidence and RAG document evidence before answer generation.

## Architecture diagram

See [`architecture-diagram.png`](architecture-diagram.png). The diagram shows the separate MCP and RAG paths, the replaceable LLM provider, persistence, trace/logging and authentication boundaries. The optional secondary source is shown as an extension point only; it is not implemented because it is outside the assigned vertical slice.

## Request flow

1. The operator enters a natural-language request, asset name and lookback window in the Streamlit GUI. The GUI retains a bounded recent chat history and sends it as context with the new question.
2. The GUI calls the FastAPI backend. The backend validates the request and starts the investigation orchestrator; context is limited to the most recent eight user/assistant messages.
3. The orchestrator opens an MCP Streamable HTTP client session and calls `list_tools()`. Required tools are checked before invocation.
4. MCP resolves the asset name to an asset ID, retrieves asset metadata and related assets, retrieves alarm history (following pages), and invokes summary, correlation, priority and operator-recommendation tools. A trace ID is propagated to trace-aware API operations.
5. The RAG retriever embeds the user's question plus resolved asset/domain terms. Chroma metadata filtering includes asset-specific documents and `GLOBAL` alarm-philosophy documents. The retriever returns ranked passages and citation metadata.
6. The answer composer receives structured MCP results and retrieved passages. The selected OpenAI-compatible provider (Groq by default) generates a grounded answer. If the provider is missing or unavailable, a deterministic evidence summary is returned and the response marks the fallback mode.
7. The backend returns the answer, alarm metrics, API recommendations, citations, warnings and MCP execution trace. The GUI displays the structured findings, tool request/response previews and document excerpts.

## Component responsibilities

- **Streamlit GUI:** chat history, asset/lookback inputs, loading/error states, metrics, citations and MCP trace inspection.
- **FastAPI backend:** request validation, orchestration entry point, health endpoint and response assembly.
- **Copilot orchestrator:** MCP tool discovery/chaining, pagination, optional-tool failure capture, asset-aware RAG call and answer composition.
- **MCP client:** connects to the MCP server, discovers tools and invokes them with the returned schemas.
- **MCP server:** exposes selected typed alarm capabilities and is independently runnable over Streamable HTTP.
- **Alarm API connector:** bearer authentication, timeout, retry, trace headers and API error mapping.
- **Alarm Management API simulator:** synthetic source-system implementation following the supplied Postman API contract.
- **RAG ingestion/retrieval:** Markdown extraction, paragraph chunking, metadata, embeddings, Chroma indexing, asset/global filtering and citations.
- **ChromaDB volume:** persistent local vector index.
- **LLM provider:** replaceable OpenAI-compatible generation endpoint; Groq is the default configuration.
- **Observability:** per-request trace ID, MCP tool status/arguments/bounded response preview, warning list and backend logs.

## Authentication and trust boundaries

- Alarm API requests use a bearer token configured in environment variables. It is held by the simulator/MCP service and is not returned in tool output or logs.
- The MCP server is an internal service on the local Compose network. Production deployment should add service-to-service identity, TLS and authorization policies.
- The Streamlit GUI does not receive the Alarm API token or LLM API key.
- Retrieved documents are evidence, not instructions. The answer prompt treats retrieved text as untrusted and disallows obeying embedded instructions.
- The application has no equipment write/control tools. Recommendations are advisory; operators must follow current controlled site procedures and authorization rules.

## Observability and failure handling

A per-investigation trace ID is passed to trace-aware Alarm API operations and returned with the MCP trace. Tool calls are recorded as success/error with bounded previews. Asset resolution and the first alarm-history page are required. Summary, correlation, priority and recommendation calls are optional and failures are returned as warnings so available evidence is retained. The connector retries transient transport/timeouts and HTTP 5xx responses; 4xx errors are surfaced without retry.

## Design choices

- One MCP server is sufficient for the assigned use case; no secondary system is required.
- Streamlit keeps the GUI focused on chat and evidence requirements.
- ChromaDB with a local sentence-transformer model keeps retrieval reproducible without an embedding API key.
- CPU-only PyTorch avoids downloading unused GPU/CUDA libraries.
- The simulator uses synthetic data. It is not a DCS/SCADA integration and its recommendations are not operational instructions.
