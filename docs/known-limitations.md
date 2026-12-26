# Known Limitations and Future Improvements

- Asset, alarm and procedure records are synthetic assignment data; they are not plant-approved or operationally authoritative.
- The MCP server is intended for the internal local Compose network. Production requires service identity, authorization policy, TLS and network segmentation.
- RAG currently supports Markdown/UTF-8 only, paragraph chunking without overlap, vector-only retrieval and no reranker or hybrid sparse search.
- The included sample corpus is small. Relevance thresholds and chunking should be calibrated with a larger, domain-labelled corpus before operational use.
- The simulator's correlation, priority and recommendation logic are transparent demonstration heuristics, not validated process-safety analytics.
- The LLM is optional for smoke testing. Live generated answers require a valid API key and supported model ID for the selected provider. Groq was verified with `openai/gpt-oss-120b` during this implementation workflow; xAI and OpenAI endpoints are configurable alternatives.
- The solution provides decision support only. It has no equipment-control tools, ticketing system, secondary MCP server or production deployment configuration.
- A candidate-recorded demo video (maximum 10 minutes), repository screenshots, GitHub repository/PR and clean-environment test evidence must be added by the submitter; they are not fabricated in this package.

## Future improvements

- Add PDF/Word extraction, semantic chunking and source-version/deletion reconciliation.
- Evaluate hybrid BM25 + vector retrieval and reranking using a labelled industrial query set.
- Add richer structured telemetry, request/conversation IDs and OpenTelemetry export.
- Add deployment-grade MCP service authentication and policy enforcement.
