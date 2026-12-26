"""Deterministic Alarm Management API simulator implementing the supplied Postman contract."""
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Any
import uuid, os

app = FastAPI(title="Alarm Management API Simulator", version="1.0.0")
TOKEN = os.getenv("ALARM_API_TOKEN", "local-dev-token")
ASSETS = [
 {"asset_id":"BFP-101","name":"Boiler Feed Pump 101","unit":"Unit 2","area":"Boiler House","type":"Pump","criticality":"A","site":"EastRefinery","related_assets":["MOTOR-101","BFP-102"],"description":"Boiler feed water pump serving Unit 2."},
 {"asset_id":"MOTOR-101","name":"Boiler Feed Pump 101 Motor","unit":"Unit 2","area":"Boiler House","type":"Motor","criticality":"A","site":"EastRefinery","related_assets":["BFP-101"]},
 {"asset_id":"BFP-102","name":"Boiler Feed Pump 102","unit":"Unit 2","area":"Boiler House","type":"Pump","criticality":"A","site":"EastRefinery","related_assets":["MOTOR-102"]},
 {"asset_id":"COMP-201","name":"Compressor 201","unit":"Unit 3","area":"Compression","type":"Compressor","criticality":"A","site":"EastRefinery","related_assets":["MOTOR-201"]},
]
NOW = datetime.now(timezone.utc)
def stamp(days: int, hours: int=0): return (NOW-timedelta(days=days,hours=hours)).isoformat()
ALARMS=[]
for i in range(18):
    ALARMS.append({"alarm_id":f"ALM-BFP101-{i+1:03}","asset_id":"BFP-101","alarm_name":["Discharge Pressure Low","Suction Pressure Low","Bearing Temperature High"][i%3],
      "severity":"critical" if i%5==0 else "high","status":"active" if i in (0,1) else "cleared",
      "start_time":stamp(i*4+1),"end_time":None if i in (0,1) else stamp(i*4),"ack_delay_minutes":3+(i%7)*2,
      "description":"Recurring operating alarm; verify process conditions and equipment health."})
ALARMS += [{"alarm_id":"ALM-BFP102-001","asset_id":"BFP-102","alarm_name":"Discharge Pressure Low","severity":"high","status":"active","start_time":stamp(2),"end_time":None,"ack_delay_minutes":5,"description":"Pressure deviation."}]

def auth(authorization: str | None):
    if authorization != f"Bearer {TOKEN}": raise HTTPException(401,"Invalid or missing bearer token")
def trace(trace_id: str | None, x_client_id: str | None, x_metadata_tag: str | None):
    return {"trace_id":trace_id or str(uuid.uuid4()),"x_client_id":x_client_id,"x_metadata_tag":x_metadata_tag}
class TimeRange(BaseModel): start_time: str; end_time: str
class SummaryRequest(BaseModel): asset_ids:list[str]; time_range:TimeRange; severity:list[str]=["high","critical"]; group_by:list[str]=["alarm_name"]; kpis:list[str]=["alarm_count"]
class TrendRequest(BaseModel): asset_ids:list[str]; time_range:TimeRange; bucket:str="daily"; metrics:list[str]=["alarm_count"]
class CorrelationRequest(BaseModel): asset_ids:list[str]; time_range:TimeRange; correlation_method:str="cooccurrence"; lag_window_minutes:int=15; severity_threshold:str="medium"; min_support:int=1
class FloodRequest(BaseModel): unit:str; time_range:TimeRange; threshold_count:int=10; rolling_window_minutes:int=10
class RationalizationRequest(BaseModel): asset_ids:list[str]; time_range:TimeRange; recurrence_threshold:int=5; stale_minutes_threshold:int=180
class PriorityRequest(BaseModel): alarm_id:str
class RecommendationRequest(BaseModel): alarm_id:str; include_related:bool=True; include_asset_context:bool=True; include_historical_pattern:bool=True
class GenerateRequest(BaseModel): calculation_type:str; filters:dict[str,Any]
class ExecuteRequest(BaseModel): calculation_id:str; filters:dict[str,Any]
CALCS:dict[str,dict]={}
@app.get('/health')
def health(): return {"status":"ok","service":"alarm-management-api","version":"1.0.0"}
@app.get('/assets/search')
def search_assets(
    query: str = Query(min_length=1),
    limit: int = Query(default=10, ge=1, le=50),
    unit: str | None = None,
    authorization: str | None = Header(None),
):
    auth(authorization)
    matches = [
        asset for asset in ASSETS
        if (query.lower() in asset['name'].lower() or query.lower() in asset['asset_id'].lower())
        and (unit is None or asset['unit'].lower() == unit.lower())
    ]
    return {"items": matches[:limit], "total": len(matches)}
@app.get('/assets/{asset_id}/metadata')
def asset_metadata(asset_id:str,authorization:str|None=Header(None)):
    auth(authorization); asset=next((a for a in ASSETS if a['asset_id']==asset_id),None)
    if not asset: raise HTTPException(404,"Asset not found")
    return {**asset,"metadata":{"manufacturer":"Industrial Rotating Equipment Co.","commissioned_year":2018}}
@app.get('/alarms')
def get_alarms(
    asset_id: str | None = None,
    unit: str | None = None,
    site: str | None = None,
    status: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    sort_by: str = "start_time",
    sort_order: str = "desc",
    authorization: str | None = Header(None),
):
    """List alarms using the asset, unit, site, status, time and pagination filters in Postman."""
    auth(authorization)
    assets_by_id = {asset['asset_id']: asset for asset in ASSETS}
    rows = []
    for alarm in ALARMS:
        asset = assets_by_id.get(alarm['asset_id'], {})
        if asset_id and alarm['asset_id'] != asset_id:
            continue
        if unit and asset.get('unit', '').lower() != unit.lower():
            continue
        if site and asset.get('site', '').lower() != site.lower():
            continue
        if status and alarm.get('status', '').lower() != status.lower():
            continue
        if start_time and alarm['start_time'] < start_time:
            continue
        if end_time and alarm['start_time'] > end_time:
            continue
        rows.append(alarm)

    allowed_sort_fields = {'start_time', 'severity', 'alarm_name', 'ack_delay_minutes'}
    sort_field = sort_by if sort_by in allowed_sort_fields else 'start_time'
    rows.sort(key=lambda alarm: alarm.get(sort_field, ''), reverse=sort_order.lower() != 'asc')
    start = (page - 1) * page_size
    return {
        "items": rows[start:start + page_size],
        "page": page,
        "page_size": page_size,
        "total": len(rows),
        "total_pages": (len(rows) + page_size - 1) // page_size,
    }
@app.get('/alarms/{alarm_id}')
def get_alarm(alarm_id:str,authorization:str|None=Header(None)):
    auth(authorization); row=next((a for a in ALARMS if a['alarm_id']==alarm_id),None)
    if not row: raise HTTPException(404,"Alarm not found")
    return row
@app.post('/alarms/summary')
def summary(req:SummaryRequest,authorization:str|None=Header(None),trace_id:str|None=Header(None, alias="trace_id"),x_client_id:str|None=Header(None),x_metadata_tag:str|None=Header(None)):
    auth(authorization); rows=[a for a in ALARMS if a['asset_id'] in req.asset_ids and a['severity'] in req.severity and req.time_range.start_time<=a['start_time']<=req.time_range.end_time]
    groups={}
    for a in rows: groups[a['alarm_name']]=groups.get(a['alarm_name'],0)+1
    return {"asset_ids":req.asset_ids,"alarm_count":len(rows),"recurring_rate":round(sum(v for v in groups.values() if v>1)/max(len(rows),1),2),"avg_ack_delay":round(sum(a['ack_delay_minutes'] for a in rows)/max(len(rows),1),1),"groups":groups,"trace":trace(trace_id,x_client_id,x_metadata_tag)}
@app.post('/alarms/trends')
def trends(req:TrendRequest,authorization:str|None=Header(None)):
    auth(authorization); rows=[a for a in ALARMS if a['asset_id'] in req.asset_ids and req.time_range.start_time<=a['start_time']<=req.time_range.end_time]
    buckets={}
    for a in rows:
        day=a['start_time'][:10]; buckets.setdefault(day,[]).append(a)
    return {"bucket":req.bucket,"points":[{"date":d,"alarm_count":len(v),"avg_ack_delay":round(sum(x['ack_delay_minutes'] for x in v)/len(v),1)} for d,v in sorted(buckets.items())]}
@app.post('/alarms/correlation')
def correlation(req:CorrelationRequest,authorization:str|None=Header(None),trace_id:str|None=Header(None, alias="trace_id"),x_client_id:str|None=Header(None),x_metadata_tag:str|None=Header(None)):
    auth(authorization); rows=[a for a in ALARMS if a['asset_id'] in req.asset_ids and req.time_range.start_time<=a['start_time']<=req.time_range.end_time]
    counts={}
    for a in rows: counts[a['alarm_name']]=counts.get(a['alarm_name'],0)+1
    return {"method":req.correlation_method,"correlated_patterns":[{"alarm_name":k,"occurrences":v,"relationship":"recurring on investigated asset"} for k,v in counts.items() if v>=req.min_support],"trace":trace(trace_id,x_client_id,x_metadata_tag)}
@app.post('/alarms/flood-analysis')
def flood(req: FloodRequest, authorization: str | None = Header(None)):
    auth(authorization)
    unit_asset_ids = {asset['asset_id'] for asset in ASSETS if asset['unit'] == req.unit}
    rows = [
        alarm for alarm in ALARMS
        if alarm['asset_id'] in unit_asset_ids
        and req.time_range.start_time <= alarm['start_time'] <= req.time_range.end_time
    ]
    event_times = sorted(
        datetime.fromisoformat(alarm['start_time'].replace('Z', '+00:00'))
        for alarm in rows
    )
    window = timedelta(minutes=req.rolling_window_minutes)
    max_rolling_count = 0
    left = 0
    for right, event_time in enumerate(event_times):
        while event_time - event_times[left] > window:
            left += 1
        max_rolling_count = max(max_rolling_count, right - left + 1)
    return {
        "unit": req.unit,
        "alarm_count": len(rows),
        "threshold_count": req.threshold_count,
        "max_rolling_count": max_rolling_count,
        "flood_detected": max_rolling_count >= req.threshold_count,
        "rolling_window_minutes": req.rolling_window_minutes,
    }
@app.post('/alarms/rationalization-candidates')
def rationalization(req:RationalizationRequest,authorization:str|None=Header(None)):
    auth(authorization); rows=[a for a in ALARMS if a['asset_id'] in req.asset_ids and req.time_range.start_time<=a['start_time']<=req.time_range.end_time]
    counts={}
    for a in rows: counts[a['alarm_name']]=counts.get(a['alarm_name'],0)+1
    return {"candidates":[{"alarm_name":k,"occurrences":v,"reason":"Recurring alarm; review setpoint, deadband and operating context"} for k,v in counts.items() if v>=req.recurrence_threshold]}
@app.post('/alarms/priority-score')
def priority(req:PriorityRequest,authorization:str|None=Header(None)):
    auth(authorization); a=next((x for x in ALARMS if x['alarm_id']==req.alarm_id),None)
    if not a: raise HTTPException(404,"Alarm not found")
    score=90 if a['severity']=="critical" else 75 if a['severity']=="high" else 40
    return {"alarm_id":a['alarm_id'],"priority_score":score,"priority":"P1" if score>=85 else "P2","factors":["severity","asset criticality","recurrence"]}
@app.post('/recommendations/operator-actions')
def recommendations(req:RecommendationRequest,authorization:str|None=Header(None),trace_id:str|None=Header(None, alias="trace_id"),x_client_id:str|None=Header(None),x_metadata_tag:str|None=Header(None)):
    auth(authorization); a=next((x for x in ALARMS if x['alarm_id']==req.alarm_id),None)
    if not a: raise HTTPException(404,"Alarm not found")
    return {"alarm_id":a['alarm_id'],"recommended_actions":["Verify suction and discharge pressure against approved operating limits.","Check pump vibration, bearing temperature and seal leakage.","Confirm suction strainer condition and upstream supply stability.","Follow the approved pump operating procedure; escalate if limits are exceeded."],"basis":["alarm severity","recurrence history","asset context"],"trace":trace(trace_id,x_client_id,x_metadata_tag)}
@app.post('/calculation-code/generate')
def calc_generate(req:GenerateRequest,authorization:str|None=Header(None)):
    auth(authorization); cid=str(uuid.uuid4()); CALCS[cid]=req.model_dump(); return {"calculation_id":cid,"status":"generated","calculation_type":req.calculation_type}
@app.post('/calculation-code/execute')
def calc_execute(req:ExecuteRequest,authorization:str|None=Header(None),trace_id:str|None=Header(None, alias="trace_id"),x_client_id:str|None=Header(None),x_metadata_tag:str|None=Header(None)):
    auth(authorization)
    if req.calculation_id not in CALCS: raise HTTPException(404,"Calculation not found")
    return {"calculation_id":req.calculation_id,"status":"completed","result":{"note":"Synthetic simulator result"},"trace":trace(trace_id,x_client_id,x_metadata_tag)}
@app.get('/analytics/kpi-definitions')
def kpis(authorization:str|None=Header(None)):
    auth(authorization); return {"items":[{"name":"alarm_count","description":"Number of alarms in range"},{"name":"recurring_rate","description":"Share of alarms belonging to recurring groups"},{"name":"avg_ack_delay","description":"Average acknowledgement delay in minutes"}]}
