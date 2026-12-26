"""Live acceptance test. Run with RUN_LIVE_E2E=1 after `docker compose up` and RAG ingestion."""
import os
import pytest
import httpx

@pytest.mark.skipif(os.getenv('RUN_LIVE_E2E') != '1', reason='requires running Compose services and an ingested RAG index')
def test_boiler_feed_pump_mcp_plus_rag_acceptance():
    response=httpx.post('http://localhost:8080/api/investigate',json={
        'question':'Investigate recurring high-severity alarms for Boiler Feed Pump 101 over the last 90 days. Identify recurring patterns and likely contributing factors. Retrieve the relevant operating procedure and alarm philosophy documents. Provide recommended actions with source evidence and citations. Clearly distinguish observed facts from potential causes.',
        'asset_query':'Boiler Feed Pump 101','days':90},timeout=180)
    assert response.status_code==200, response.text
    result=response.json()
    assert result['asset']['asset_id']=='BFP-101'
    assert result['mcp_trace'] and any(x['tool']=='search_assets' for x in result['mcp_trace'])
    assert result['citations'] and any('bfp-101' in x['source'].lower() for x in result['citations'])
    assert any('alarm-philosophy' in x['source'].lower() for x in result['citations'])
    assert result['alarm_summary']['alarm_count']>0
