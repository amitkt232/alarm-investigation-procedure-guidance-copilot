# Design Decisions

1. Implement one complete Alarm Investigation and Procedure Guidance vertical slice rather than multiple unrelated copilots.
2. Keep the Alarm API simulator, MCP server, MCP client/orchestrator, RAG retrieval and GUI as separate components.
3. Keep all Alarm API access behind MCP. The orchestration layer discovers tools at runtime and chains typed tool calls.
4. Use local Sentence Transformers embeddings and persistent ChromaDB to avoid a second external API dependency for retrieval.
5. Use asset-aware RAG metadata: pump-specific documents are tagged `BFP-101`; site-wide alarm philosophy is tagged `GLOBAL`. Retrieval includes both scopes for an identified asset.
6. Use a replaceable OpenAI-compatible LLM client. Groq is the configured default (`openai/gpt-oss-120b`); xAI and OpenAI can be selected with provider-specific endpoints and model IDs.
7. Install CPU-only PyTorch in Docker because this project uses local CPU embeddings and does not need CUDA libraries.
8. No LangGraph, multi-agent supervisor, ticketing integration, secondary MCP server, cloud deployment or equipment-control actions are included because they are not required for the assigned vertical slice.
