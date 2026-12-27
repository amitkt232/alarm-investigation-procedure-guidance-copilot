"""Typed HTTP connector for the Alarm Management API simulator."""
from __future__ import annotations
import asyncio, logging, uuid
from typing import Any
import httpx

log = logging.getLogger(__name__)

class AlarmAPIError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code

class AlarmAPIClient:
    def __init__(self, base_url: str, token: str, timeout: float = 8.0, retries: int = 2):
        self.base_url, self.token, self.timeout, self.retries = base_url.rstrip('/'), token, timeout, retries

    async def request(self, method: str, path: str, *, params: dict | None = None,
                      body: dict | None = None, trace_id: str | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.token}", "trace_id": trace_id or str(uuid.uuid4()),
                   "x-client-id": "alarm-mcp-server", "x-metadata-tag": "copilot-investigation"}
        last_error: Exception | None = None
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            for attempt in range(self.retries + 1):
                try:
                    response = await client.request(method, path, params=params, json=body, headers=headers)
                    if response.status_code >= 500 and attempt < self.retries:
                        await asyncio.sleep(0.15 * (attempt + 1)); continue
                    if response.is_error:
                        raise AlarmAPIError(f"Alarm API returned HTTP {response.status_code}", response.status_code)
                    return response.json()
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_error = exc
                    if attempt < self.retries:
                        await asyncio.sleep(0.15 * (attempt + 1)); continue
                except AlarmAPIError:
                    raise
        raise AlarmAPIError(f"Alarm API unavailable after retries: {type(last_error).__name__}")

    async def search_assets(self, query: str, limit: int = 10):
        return await self.request("GET", "/assets/search", params={"query": query, "limit": limit})
    async def asset_metadata(self, asset_id: str):
        return await self.request("GET", f"/assets/{asset_id}/metadata")
    async def alarms(self, asset_id: str, page: int = 1, page_size: int = 50):
        return await self.request("GET", "/alarms", params={"asset_id": asset_id, "page": page,
            "page_size": page_size, "sort_by": "start_time", "sort_order": "desc"})
    async def alarm_summary(self, asset_ids: list[str], start_time: str, end_time: str, trace_id: str):
        return await self.request("POST", "/alarms/summary", trace_id=trace_id, body={"asset_ids":asset_ids,
            "time_range":{"start_time":start_time,"end_time":end_time},"severity":["high","critical"],
            "group_by":["alarm_name"],"kpis":["alarm_count","recurring_rate","avg_ack_delay"]})
    async def alarm_trends(self, asset_ids: list[str], start_time: str, end_time: str):
        return await self.request("POST", "/alarms/trends", body={"asset_ids":asset_ids,
            "time_range":{"start_time":start_time,"end_time":end_time},"bucket":"daily",
            "metrics":["alarm_count","avg_ack_delay"]})
    async def correlation(self, asset_ids: list[str], start_time: str, end_time: str, trace_id: str):
        return await self.request("POST", "/alarms/correlation", trace_id=trace_id, body={"asset_ids":asset_ids,
            "time_range":{"start_time":start_time,"end_time":end_time},"correlation_method":"cooccurrence",
            "lag_window_minutes":15,"severity_threshold":"medium","min_support":1})
    async def priority_score(self, alarm_id: str):
        return await self.request("POST", "/alarms/priority-score", body={"alarm_id":alarm_id})
    async def operator_actions(self, alarm_id: str, trace_id: str):
        return await self.request("POST", "/recommendations/operator-actions", trace_id=trace_id,
            body={"alarm_id":alarm_id,"include_related":True,"include_asset_context":True,
                  "include_historical_pattern":True})
