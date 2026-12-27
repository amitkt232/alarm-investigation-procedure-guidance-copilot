# Demo Recording Script (up to 10 minutes)

Record only after a clean startup and successful RAG ingestion. Do not show API keys or `.env` values.

1. **0:00–0:45 — Problem and scope:** Introduce the assigned Alarm Investigation and Procedure Guidance Copilot. State that all data is synthetic and the UI is decision support only.
2. **0:45–1:30 — Architecture:** Briefly show `docs/architecture-diagram.png`. Explain the MCP path (Alarm API through MCP) and RAG path (documents through ChromaDB).
3. **1:30–2:30 — Running services:** Show `docker compose ps` with API, MCP server, backend and frontend running. Show health endpoints without exposing credentials.
4. **2:30–3:30 — MCP tool discovery:** Show the MCP server tool catalog or the trace after an investigation. Explain `list_tools()` and tool chaining.
5. **3:30–6:30 — Acceptance scenario:** In the GUI, ask: “Investigate recurring high-severity alarms for Boiler Feed Pump 101 over the last 90 days. Identify recurring alarm patterns and likely contributing factors. Retrieve the relevant operating procedure and alarm philosophy documents. Provide recommended actions with supporting evidence and document citations. Clearly distinguish observed facts from potential causes.”
6. **6:30–7:45 — Evidence and trace:** Expand alarm findings, MCP trace and document citations. Point to BFP-specific and GLOBAL alarm-philosophy source metadata. Explain which recommendations are and are not supported by the supplied procedure.
7. **7:45–8:45 — Degraded case:** Show a safe degraded case, such as no relevant retrieval or a disabled/invalid LLM configuration in a local test environment. Explain fallback/warning behavior; restore the valid configuration afterward.
8. **8:45–9:30 — Tests:** Show the actual pytest summary, including the live acceptance test result.
9. **9:30–10:00 — Limitations:** State synthetic data, Markdown-only corpus, vector-only retrieval and no equipment-control capability.

Paste the final recording URL into the README before submitting.
