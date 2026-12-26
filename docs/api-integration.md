# Alarm API Integration

The supplied Postman collections are the source contract. The simulator implements the documented health, asset search/metadata, alarm list/detail, summary, trends, correlation, flood analysis, rationalization candidates, priority score, operator recommendations, calculation-code generate/execute and KPI-definition routes.

Protected routes require `Authorization: Bearer <ALARM_API_TOKEN>`. Trace-aware routes accept `trace_id`, `x-client-id` and `x-metadata-tag`. Asset search supports query, limit and unit filtering. Alarm listing supports asset ID, unit, site, status, time-window filters, page/page_size and sorting, including the filters used by the chaining collection.

The MCP server's `AlarmAPIClient` owns HTTP authentication, timeout, retry and API error translation. The copilot orchestration layer accesses structured alarm data only through the MCP client session; it discovers tools before invocation and passes asset IDs/alarm IDs from one tool result into subsequent tool calls.

The simulator data is synthetic and deterministic in structure. It is not connected to a DCS, SCADA or production historian.
