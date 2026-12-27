from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from apps.backend.alarm_simulator import app

client = TestClient(app)
HEADERS = {"Authorization": "Bearer local-dev-token"}


def test_health_is_public():
    assert client.get("/health").json()["status"] == "ok"


def test_asset_search_requires_auth():
    assert client.get("/assets/search", params={"query": "Boiler"}).status_code == 401


def test_asset_search_returns_bfp101():
    response = client.get(
        "/assets/search",
        params={"query": "Boiler Feed Pump 101"},
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["items"][0]["asset_id"] == "BFP-101"


def test_asset_search_supports_unit_filter_from_postman_chaining():
    response = client.get(
        "/assets/search",
        params={"query": "motor", "unit": "Unit 2", "limit": 5},
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["items"]
    assert all(item["unit"] == "Unit 2" for item in response.json()["items"])


def test_alarm_pagination():
    response = client.get(
        "/alarms",
        params={"asset_id": "BFP-101", "page": 1, "page_size": 5},
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert len(response.json()["items"]) == 5
    assert response.json()["total"] >= 5


def test_alarm_list_supports_site_unit_status_and_time_filters():
    start = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()
    end = datetime.now(timezone.utc).isoformat()
    response = client.get(
        "/alarms",
        params={
            "site": "EastRefinery",
            "unit": "Unit 2",
            "status": "active",
            "start_time": start,
            "end_time": end,
            "page": 1,
            "page_size": 20,
        },
        headers=HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["items"]
    assert all(item["status"] == "active" for item in response.json()["items"])
    assert all(item["asset_id"] in {"BFP-101", "BFP-102", "MOTOR-101"} for item in response.json()["items"])


def test_priority_score_not_found():
    response = client.post(
        "/alarms/priority-score",
        json={"alarm_id": "missing"},
        headers=HEADERS,
    )
    assert response.status_code == 404
