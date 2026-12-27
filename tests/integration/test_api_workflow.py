from fastapi.testclient import TestClient
from apps.backend.alarm_simulator import app
client=TestClient(app)
H={'Authorization':'Bearer local-dev-token'}
def test_summary_and_trace_headers():
    from datetime import datetime,timezone,timedelta
    now=datetime.now(timezone.utc); start=(now-timedelta(days=90)).isoformat(); end=now.isoformat()
    r=client.post('/alarms/summary',headers={**H,'trace_id':'test-trace','x-client-id':'pytest','x-metadata-tag':'e2e'},json={
      'asset_ids':['BFP-101'],'time_range':{'start_time':start,'end_time':end},'severity':['high','critical'],
      'group_by':['alarm_name'],'kpis':['alarm_count','recurring_rate','avg_ack_delay']})
    assert r.status_code==200 and r.json()['trace']['trace_id']=='test-trace'
