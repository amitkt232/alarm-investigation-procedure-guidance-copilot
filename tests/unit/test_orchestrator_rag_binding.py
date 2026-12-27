import asyncio

from apps.backend.orchestrator import InvestigationOrchestrator


class CapturingRetriever:
    def __init__(self):
        self.query = None
        self.top_k = None
        self.asset_id = None

    def retrieve(self, query, top_k=5, asset_id=None):
        self.query = query
        self.top_k = top_k
        self.asset_id = asset_id
        return [{
            "source": "alarm-philosophy.md",
            "section": "chunk-1",
            "score": 0.75,
            "text": "Repeated alarms should be investigated using process evidence.",
            "document_type": "alarm_philosophy",
            "asset_id": "GLOBAL",
        }]


async def fake_mcp_investigation(_asset_query, _days):
    return ({
        "asset": {"asset_id": "BFP-101", "name": "Boiler Feed Pump 101"},
        "summary": {"alarm_count": 18, "avg_ack_delay": 8.3, "groups": {"Pressure Low": 12}},
        "correlation": {},
        "priority": {},
        "api_recommendations": {"recommended_actions": []},
        "high_severity_alarms": [],
        "trace_id": "test-trace",
        "warnings": [],
    }, [])


async def fake_compose(_question, _plant, _documents, _days, _context=None):
    return "Grounded test answer", "llm", "groq"


def test_orchestrator_passes_asset_and_user_query_to_rag(monkeypatch):
    retriever = CapturingRetriever()
    engine = InvestigationOrchestrator(retriever)
    monkeypatch.setattr(engine, "_mcp_investigation", fake_mcp_investigation)
    monkeypatch.setattr(engine, "_compose", fake_compose)

    result = asyncio.run(
        engine.investigate(
            "Also retrieve the alarm philosophy and explain repeated alarms.",
            "Boiler Feed Pump 101",
            90,
            [{"role": "user", "content": "Earlier I asked about the alarm philosophy."}],
        )
    )

    assert retriever.asset_id == "BFP-101"
    assert retriever.top_k == 8
    assert "alarm philosophy" in retriever.query.lower()
    assert "Also retrieve the alarm philosophy" in retriever.query
    assert "Earlier I asked about the alarm philosophy" in retriever.query
    assert result["citations"][0]["source"] == "alarm-philosophy.md"
    assert result["answer_generation"]["provider"] == "groq"
