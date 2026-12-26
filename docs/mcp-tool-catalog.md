# MCP Tool Catalog

The candidate-developed server is `mcp-servers/alarm-management/server.py`. It uses MCP Streamable HTTP at `http://localhost:9000/mcp` and can be started independently with `python mcp-servers/alarm-management/server.py` after setting `ALARM_API_BASE_URL` and `ALARM_API_TOKEN`.

The FastMCP server exposes typed function arguments and structured JSON results. The MCP client calls `list_tools()` at runtime, checks required tool availability, and uses `call_tool()` with schema-compatible argument names.

## Shared connector behavior

- **Authentication:** `Authorization: Bearer <ALARM_API_TOKEN>` is added by the connector. The token remains in the MCP service environment and is not returned by tools or logged.
- **Trace metadata:** `trace_id`, `x-client-id=alarm-mcp-server`, and `x-metadata-tag=copilot-investigation` are sent on requests. A workflow trace ID is reused for summary/correlation/recommendation calls.
- **Timeout and retry:** 8-second HTTP timeout; up to two retries for transport/timeouts and HTTP 5xx with short backoff. Client errors (4xx) are not retried.
- **Error behavior:** API errors are mapped to `AlarmAPIError` and returned as MCP tool errors. The MCP client records success/error status and bounded response previews in the GUI trace.
- **Pagination:** `get_alarms` accepts `page` and `page_size`; the orchestration layer follows the returned `total_pages` up to a safety cap.

## Tools

| Tool | Typed inputs | Purpose and API operation | Output shape |
|---|---|---|---|
| `search_assets` | `query: str`, `limit: int = 10` | Resolve a natural-language asset name or identifier. `GET /assets/search`. | `{items: [{asset_id, name, unit, area, type, criticality, related_assets, ...}], total: int}` |
| `get_asset_metadata` | `asset_id: str` | Retrieve asset metadata, criticality, unit and related assets. `GET /assets/{asset_id}/metadata`. | Asset object with `metadata` (manufacturer and commissioned year in simulator). |
| `get_alarms` | `asset_id: str`, `page: int = 1`, `page_size: int = 50` | Retrieve paginated alarm history. `GET /alarms`. | `{items: [alarm], page, page_size, total, total_pages}` |
| `get_alarm_summary` | `asset_id: str`, `start_time: str`, `end_time: str`, `trace_id: str` | Summarize high/critical alarm counts, recurrence, groups and acknowledgement delay. `POST /alarms/summary`. | `{asset_ids, alarm_count, recurring_rate, avg_ack_delay, groups, trace}` |
| `get_alarm_trends` | `asset_id: str`, `start_time: str`, `end_time: str` | Retrieve daily alarm-count and acknowledgement-delay trends. `POST /alarms/trends`. | `{bucket, points: [{date, alarm_count, avg_ack_delay}]}` |
| `correlate_alarms` | `asset_id: str`, `start_time: str`, `end_time: str`, `trace_id: str` | Identify recurring/co-occurring alarm patterns. `POST /alarms/correlation`. | `{method, correlated_patterns, trace}` |
| `score_alarm_priority` | `alarm_id: str` | Score a representative high/critical alarm. `POST /alarms/priority-score`. | `{alarm_id, priority_score, priority, factors}` |
| `get_operator_recommendations` | `alarm_id: str`, `trace_id: str` | Retrieve simulator-generated advisory checks. `POST /recommendations/operator-actions`. | `{alarm_id, recommended_actions, basis, trace}` |

## Example invocation

Input to `get_alarm_summary`:

```json
{
  "asset_id": "BFP-101",
  "start_time": "2026-09-26T00:00:00+00:00",
  "end_time": "2026-12-25T00:00:00+00:00",
  "trace_id": "trace-example"
}
```

Representative output:

```json
{
  "asset_ids": ["BFP-101"],
  "alarm_count": 18,
  "recurring_rate": 1.0,
  "avg_ack_delay": 8.3,
  "groups": {
    "Discharge Pressure Low": 6,
    "Suction Pressure Low": 6,
    "Bearing Temperature High": 6
  },
  "trace": {
    "trace_id": "trace-example",
    "x_client_id": "alarm-mcp-server",
    "x_metadata_tag": "copilot-investigation"
  }
}
```

The Postman API collection also specifies flood analysis, rationalization, calculation-code and KPI-definition endpoints. These are implemented by the simulator to honor the API contract. The selected MCP tools focus on the assigned alarm-investigation workflow and minimum MCP scope; the copilot does not call the Alarm API directly.
