from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from apps.backend.alarm_simulator import app

client = TestClient(app)
HEADERS = {"Authorization": "Bearer local-dev-token"}


def time_range():
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=90)
    return {"start_time": start.isoformat(), "end_time": end.isoformat()}


def test_asset_metadata_and_alarm_detail_routes():
    metadata = client.get("/assets/BFP-101/metadata", headers=HEADERS)
    assert metadata.status_code == 200
    assert metadata.json()["related_assets"] == ["MOTOR-101", "BFP-102"]
    alarm = client.get("/alarms/ALM-BFP101-001", headers=HEADERS)
    assert alarm.status_code == 200
    assert alarm.json()["severity"] == "critical"


def test_trends_correlation_flood_and_rationalization_routes():
    window = time_range()
    trends = client.post(
        "/alarms/trends",
        headers=HEADERS,
        json={"asset_ids": ["BFP-101"], "time_range": window, "bucket": "daily", "metrics": ["alarm_count"]},
    )
    assert trends.status_code == 200 and trends.json()["points"]

    correlation = client.post(
        "/alarms/correlation",
        headers={**HEADERS, "trace_id": "trace-postman", "x-client-id": "pytest"},
        json={"asset_ids": ["BFP-101"], "time_range": window, "correlation_method": "cooccurrence", "min_support": 1},
    )
    assert correlation.status_code == 200
    assert correlation.json()["trace"]["trace_id"] == "trace-postman"

    flood = client.post(
        "/alarms/flood-analysis",
        headers=HEADERS,
        json={"unit": "Unit 2", "time_range": window, "threshold_count": 10, "rolling_window_minutes": 10},
    )
    assert flood.status_code == 200 and flood.json()["unit"] == "Unit 2"

    rationalization = client.post(
        "/alarms/rationalization-candidates",
        headers=HEADERS,
        json={"asset_ids": ["BFP-101"], "time_range": window, "recurrence_threshold": 5, "stale_minutes_threshold": 180},
    )
    assert rationalization.status_code == 200
    assert rationalization.json()["candidates"]


def test_priority_recommendations_calculation_and_kpi_routes():
    priority = client.post(
        "/alarms/priority-score", headers=HEADERS, json={"alarm_id": "ALM-BFP101-001"}
    )
    assert priority.status_code == 200 and priority.json()["priority"] == "P1"

    recommendation = client.post(
        "/recommendations/operator-actions",
        headers={**HEADERS, "trace_id": "trace-actions"},
        json={"alarm_id": "ALM-BFP101-001", "include_related": True, "include_asset_context": True, "include_historical_pattern": True},
    )
    assert recommendation.status_code == 200
    assert recommendation.json()["trace"]["trace_id"] == "trace-actions"

    generated = client.post(
        "/calculation-code/generate",
        headers=HEADERS,
        json={"calculation_type": "alarm_flood_index", "filters": {"unit": "Unit 3"}},
    )
    assert generated.status_code == 200
    calculation_id = generated.json()["calculation_id"]
    executed = client.post(
        "/calculation-code/execute",
        headers={**HEADERS, "trace_id": "trace-calc"},
        json={"calculation_id": calculation_id, "filters": {"unit": "Unit 3"}},
    )
    assert executed.status_code == 200
    assert executed.json()["trace"]["trace_id"] == "trace-calc"

    kpis = client.get("/analytics/kpi-definitions", headers=HEADERS)
    assert kpis.status_code == 200
    assert {item["name"] for item in kpis.json()["items"]} >= {"alarm_count", "recurring_rate", "avg_ack_delay"}
