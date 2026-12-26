"""Candidate-developed Alarm Management MCP server (Streamable HTTP)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mcp.server.fastmcp import FastMCP

from connectors.alarm_api import AlarmAPIClient, AlarmAPIError


mcp = FastMCP("alarm-management", host="0.0.0.0", port=9000)
api = AlarmAPIClient(
    os.getenv("ALARM_API_BASE_URL", "http://localhost:8000"),
    os.getenv("ALARM_API_TOKEN", "local-dev-token"),
)


def _tool_error(exc: AlarmAPIError) -> RuntimeError:
    """Translate connector errors to concise MCP tool errors without secret data."""
    if exc.status_code is not None:
        return RuntimeError(f"Alarm Management API request failed (HTTP {exc.status_code}).")
    return RuntimeError("Alarm Management API is unavailable after configured retries.")


@mcp.tool()
async def search_assets(query: str, limit: int = 10) -> dict:
    """Search plant assets by name or identifier; returns matching asset IDs and metadata."""
    if not query.strip() or not 1 <= limit <= 50:
        raise ValueError("query is required and limit must be 1..50")
    try:
        return await api.search_assets(query, limit)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


@mcp.tool()
async def get_asset_metadata(asset_id: str) -> dict:
    """Get an asset's unit, criticality, manufacturer metadata and related equipment."""
    if not asset_id.strip():
        raise ValueError("asset_id is required")
    try:
        return await api.asset_metadata(asset_id)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


@mcp.tool()
async def get_alarms(asset_id: str, page: int = 1, page_size: int = 50) -> dict:
    """Retrieve one page of alarm history for an asset; response includes total_pages."""
    if not asset_id.strip() or page < 1 or not 1 <= page_size <= 100:
        raise ValueError("Invalid asset_id, page or page_size")
    try:
        return await api.alarms(asset_id, page, page_size)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


@mcp.tool()
async def get_alarm_summary(
    asset_id: str, start_time: str, end_time: str, trace_id: str
) -> dict:
    """Summarize high/critical alarm counts, recurrence groups and acknowledgement delay."""
    if not asset_id.strip() or end_time <= start_time:
        raise ValueError("asset_id is required and end_time must be later than start_time")
    try:
        return await api.alarm_summary([asset_id], start_time, end_time, trace_id)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


@mcp.tool()
async def get_alarm_trends(asset_id: str, start_time: str, end_time: str) -> dict:
    """Return daily alarm-count and acknowledgement-delay trends for an asset."""
    if not asset_id.strip() or end_time <= start_time:
        raise ValueError("asset_id is required and end_time must be later than start_time")
    try:
        return await api.alarm_trends([asset_id], start_time, end_time)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


@mcp.tool()
async def correlate_alarms(
    asset_id: str, start_time: str, end_time: str, trace_id: str
) -> dict:
    """Identify repeated or co-occurring alarm patterns for an asset and time window."""
    if not asset_id.strip() or end_time <= start_time:
        raise ValueError("asset_id is required and end_time must be later than start_time")
    try:
        return await api.correlation([asset_id], start_time, end_time, trace_id)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


@mcp.tool()
async def score_alarm_priority(alarm_id: str) -> dict:
    """Calculate the simulator priority score for an alarm ID."""
    if not alarm_id.strip():
        raise ValueError("alarm_id is required")
    try:
        return await api.priority_score(alarm_id)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


@mcp.tool()
async def get_operator_recommendations(alarm_id: str, trace_id: str) -> dict:
    """Retrieve advisory simulator actions; this tool never controls equipment."""
    if not alarm_id.strip():
        raise ValueError("alarm_id is required")
    try:
        return await api.operator_actions(alarm_id, trace_id)
    except AlarmAPIError as exc:
        raise _tool_error(exc) from exc


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
