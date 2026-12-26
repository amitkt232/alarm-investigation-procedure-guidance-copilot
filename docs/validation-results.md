# Validation Results

**Validation date:** 2026-12-26  
**Environment:** Windows PowerShell, Python 3.11.9, Docker Compose  
**Project:** Alarm Investigation and Procedure Guidance Copilot

## Automated test result

The final local test command was run with the live acceptance-test flag enabled:

```powershell
$env:RUN_LIVE_E2E = "1"
.\.venv\Scripts\python.exe -m pytest -v
```

**Observed result: 34 passed in 17.23 seconds; 0 failed; 0 skipped.**

The terminal summary screenshot is included at [`docs/evidence/pytest-34-passed.png`](evidence/pytest-34-passed.png).

## Live application acceptance scenario

The BFP-101 investigation was executed in the Streamlit GUI against the running Docker Compose services. The response reported `mode=llm`, provider `groq`, and model `openai/gpt-oss-120b`.

### Alarm evidence returned

- Asset: Boiler Feed Pump 101 (`BFP-101`), Unit 2, Boiler House.
- Lookback: 90 days.
- High/critical alarms: 18.
- Recurring groups: Discharge Pressure Low (6), Suction Pressure Low (6), Bearing Temperature High (6).
- Average acknowledgement delay: 8.3 minutes.

### MCP execution trace

The visible trace recorded seven successful tool calls:

1. `search_assets`
2. `get_asset_metadata`
3. `get_alarms`
4. `get_alarm_summary`
5. `correlate_alarms`
6. `score_alarm_priority`
7. `get_operator_recommendations`

### Document evidence returned

The GUI displayed passages with source citations from:

- `bfp-101-operating-procedure.md` — asset scope `BFP-101`.
- `bfp-troubleshooting-guide.md` — asset scope `BFP-101`.
- `alarm-philosophy.md` — global scope `GLOBAL`.

This confirms the combined MCP + RAG path for the assigned acceptance scenario, including asset-specific and global document retrieval.

## Runtime status

The final `docker compose up --build -d` completed. The subsequent `docker compose ps` output showed the Alarm API, MCP server, copilot backend and frontend running; the API, MCP and backend health checks reported healthy, and the frontend reported started.

## Coverage report status

A fresh coverage measurement was **not** captured with the final 34-test run. The previously bundled coverage report referred to an earlier test state and has been superseded. Generate a current report before submission with:

```powershell
.\.venv\Scripts\python.exe -m coverage run -m pytest -v
.\.venv\Scripts\python.exe -m coverage report -m
.\.venv\Scripts\python.exe -m coverage html
```

Save the resulting terminal report in this folder and the generated `htmlcov/` output locally; do not commit unnecessary generated files unless requested by the evaluator.

## Scope and safety note

All plant assets, alarms and procedures used in this assignment are synthetic demonstration data. The copilot is decision support only. It does not issue equipment-control commands, and its sample documents are not approved site procedures.
