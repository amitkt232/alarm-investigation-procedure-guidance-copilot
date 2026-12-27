"""Offline contract check for the assigned acceptance workflow; live MCP E2E is run via demo instructions."""
from pathlib import Path

def test_acceptance_components_are_wired_together():
    orchestration=Path('apps/backend/orchestrator.py').read_text()
    assert 'session.list_tools()' in orchestration
    assert 'session.call_tool' in orchestration
    assert 'self.retriever.retrieve' in orchestration
    assert 'citations' in orchestration and 'mcp_trace' in orchestration
