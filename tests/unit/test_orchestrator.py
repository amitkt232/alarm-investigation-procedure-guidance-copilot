from __future__ import annotations

import asyncio
import json
import sys
from types import SimpleNamespace

from apps.backend import orchestrator as orchestrator_module
from apps.backend.orchestrator import InvestigationOrchestrator


class FakeContext:
    async def __aenter__(self):
        return object(), object(), None

    async def __aexit__(self, *_args):
        return False


class FakeSession:
    def __init__(self, _read, _write, *, fail_summary=False):
        self.fail_summary = fail_summary
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def initialize(self):
        return None

    async def list_tools(self):
        names = [
            "search_assets",
            "get_asset_metadata",
            "get_alarms",
            "get_alarm_summary",
            "correlate_alarms",
            "score_alarm_priority",
            "get_operator_recommendations",
        ]
        return SimpleNamespace(tools=[SimpleNamespace(name=name) for name in names])

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        if name == "search_assets":
            value = {"items": [{"asset_id": "BFP-101", "name": "Boiler Feed Pump 101"}]}
        elif name == "get_asset_metadata":
            value = {"asset_id": "BFP-101", "related_assets": ["MOTOR-101"]}
        elif name == "get_alarms":
            if arguments["page"] == 1:
                value = {
                    "items": [{
                        "alarm_id": "ALM-001", "asset_id": "BFP-101",
                        "alarm_name": "Discharge Pressure Low", "severity": "critical",
                        "status": "active", "start_time": "2026-12-24T00:00:00+00:00",
                        "ack_delay_minutes": 5,
                    }],
                    "total_pages": 2,
                }
            else:
                value = {"items": [{
                    "alarm_id": "ALM-002", "asset_id": "BFP-101",
                    "alarm_name": "Suction Pressure Low", "severity": "high",
                    "status": "cleared", "start_time": "2026-12-20T00:00:00+00:00",
                    "ack_delay_minutes": 7,
                }], "total_pages": 2}
        elif name == "get_alarm_summary":
            if self.fail_summary:
                return SimpleNamespace(isError=True, content=[SimpleNamespace(text="summary unavailable")])
            value = {
                "alarm_count": 2, "recurring_rate": 1.0, "avg_ack_delay": 6.0,
                "groups": {"Discharge Pressure Low": 1, "Suction Pressure Low": 1},
            }
        elif name == "correlate_alarms":
            value = {"method": "cooccurrence", "correlated_patterns": []}
        elif name == "score_alarm_priority":
            value = {"alarm_id": "ALM-001", "priority": "P1", "priority_score": 90}
        else:
            value = {"alarm_id": "ALM-001", "recommended_actions": ["Check approved limits."]}
        return SimpleNamespace(isError=False, content=[SimpleNamespace(text=json.dumps(value))])


def install_fake_mcp(monkeypatch, *, fail_summary=False):
    session_holder = {}

    class SessionFactory(FakeSession):
        def __init__(self, read, write):
            super().__init__(read, write, fail_summary=fail_summary)
            session_holder["session"] = self

    fake_mcp = SimpleNamespace(ClientSession=SessionFactory)
    fake_client = SimpleNamespace(
        streamablehttp_client=lambda _url: FakeContext()
    )
    monkeypatch.setitem(sys.modules, "mcp", fake_mcp)
    monkeypatch.setitem(sys.modules, "mcp.client", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "mcp.client.streamable_http", fake_client)
    return session_holder


def test_mcp_workflow_discovers_tools_chains_ids_and_paginates(monkeypatch):
    session_holder = install_fake_mcp(monkeypatch)
    engine = InvestigationOrchestrator(retriever=object())

    plant, trace = asyncio.run(engine._mcp_investigation("Boiler Feed Pump 101", 90))

    called = [name for name, _arguments in session_holder["session"].calls]
    assert called[:3] == ["search_assets", "get_asset_metadata", "get_alarms"]
    assert called.count("get_alarms") == 2
    assert plant["asset"]["asset_id"] == "BFP-101"
    assert len(plant["alarms"]) == 2
    assert any(item["tool"] == "get_alarm_summary" for item in trace)
    assert all(item["status"] == "success" for item in trace)


def test_mcp_optional_failure_is_recorded_and_other_evidence_is_retained(monkeypatch):
    install_fake_mcp(monkeypatch, fail_summary=True)
    engine = InvestigationOrchestrator(retriever=object())

    plant, trace = asyncio.run(engine._mcp_investigation("Boiler Feed Pump 101", 90))

    assert plant["summary"]["derived_from_mcp_alarm_history"] is True
    assert any("Summary API unavailable" in warning for warning in plant["warnings"])
    assert any(
        item["tool"] == "get_alarm_summary" and item["status"] == "error"
        for item in trace
    )


def test_compose_uses_groq_gpt_oss_settings(monkeypatch):
    captured = {}

    class FakeAsyncOpenAI:
        def __init__(self, **kwargs):
            captured["client"] = kwargs
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        async def create(self, **kwargs):
            captured["request"] = kwargs
            return SimpleNamespace(
                choices=[SimpleNamespace(
                    message=SimpleNamespace(content="Grounded answer."), finish_reason="stop"
                )]
            )

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(AsyncOpenAI=FakeAsyncOpenAI))
    monkeypatch.setattr(orchestrator_module.settings, "llm_api_key", "test-key")
    monkeypatch.setattr(orchestrator_module.settings, "llm_provider", "groq")
    monkeypatch.setattr(orchestrator_module.settings, "llm_model", "openai/gpt-oss-120b")

    engine = InvestigationOrchestrator(retriever=object())
    answer, mode, provider = asyncio.run(
        engine._compose(
            "What happened?",
            {"asset": {"asset_id": "BFP-101", "name": "Boiler Feed Pump 101"}},
            [{"source": "sop.md", "section": "chunk-1", "text": "Check approved limits."}],
            90,
        )
    )

    assert answer == "Grounded answer."
    assert mode == "llm" and provider == "groq"
    assert captured["client"]["base_url"] == "https://api.groq.com/openai/v1"
    assert captured["request"]["extra_body"] == {"include_reasoning": False}


def test_compose_returns_deterministic_fallback_without_key(monkeypatch):
    monkeypatch.setattr(orchestrator_module.settings, "llm_api_key", "")
    monkeypatch.setattr(orchestrator_module.settings, "llm_provider", "groq")
    engine = InvestigationOrchestrator(retriever=object())
    answer, mode, provider = asyncio.run(
        engine._compose(
            "What happened?",
            {
                "asset": {"asset_id": "BFP-101", "name": "Boiler Feed Pump 101"},
                "summary": {"alarm_count": 2, "avg_ack_delay": 6, "groups": {"Pressure Low": 2}},
                "api_recommendations": {"recommended_actions": ["Check approved limits."]},
            },
            [{"text": "Use the controlled procedure."}],
            90,
        )
    )
    assert "Observed pattern" in answer
    assert mode == "deterministic_fallback"
    assert provider is None
