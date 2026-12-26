
import httpx
import pytest

from connectors.alarm_api import AlarmAPIClient, AlarmAPIError


@pytest.mark.asyncio
async def test_connector_propagates_auth_and_trace(monkeypatch):
    seen = {}

    async def handler(request):
        seen.update(dict(request.headers))
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)

    class MockClient(httpx.AsyncClient):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, transport=transport, **kwargs)

    monkeypatch.setattr("connectors.alarm_api.httpx.AsyncClient", MockClient)
    result = await AlarmAPIClient("http://test", "secret").request(
        "GET", "/health", trace_id="trace-123"
    )
    assert result == {"ok": True}
    assert seen["authorization"] == "Bearer secret"
    assert seen["trace_id"] == "trace-123"
    assert seen["x-client-id"] == "alarm-mcp-server"
    assert seen["x-metadata-tag"] == "copilot-investigation"


@pytest.mark.asyncio
async def test_connector_retries_server_error(monkeypatch):
    attempts = {"count": 0}

    async def handler(_request):
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(503, json={"detail": "temporary"})
        return httpx.Response(200, json={"ready": True})

    transport = httpx.MockTransport(handler)

    class MockClient(httpx.AsyncClient):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, transport=transport, **kwargs)

    async def no_sleep(_seconds):
        return None

    monkeypatch.setattr("connectors.alarm_api.httpx.AsyncClient", MockClient)
    monkeypatch.setattr("connectors.alarm_api.asyncio.sleep", no_sleep)
    result = await AlarmAPIClient("http://test", "secret", retries=2).request(
        "GET", "/health"
    )
    assert result == {"ready": True}
    assert attempts["count"] == 2


@pytest.mark.asyncio
async def test_connector_maps_client_error_without_retry(monkeypatch):
    attempts = {"count": 0}

    async def handler(_request):
        attempts["count"] += 1
        return httpx.Response(404, json={"detail": "not found"})

    transport = httpx.MockTransport(handler)

    class MockClient(httpx.AsyncClient):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, transport=transport, **kwargs)

    monkeypatch.setattr("connectors.alarm_api.httpx.AsyncClient", MockClient)
    with pytest.raises(AlarmAPIError) as error:
        await AlarmAPIClient("http://test", "secret", retries=2).request(
            "GET", "/missing"
        )
    assert error.value.status_code == 404
    assert attempts["count"] == 1


@pytest.mark.asyncio
async def test_connector_retries_transport_timeout(monkeypatch):
    attempts = {"count": 0}

    async def handler(_request):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise httpx.ReadTimeout("temporary timeout")
        return httpx.Response(200, json={"ok": True})

    transport = httpx.MockTransport(handler)

    class MockClient(httpx.AsyncClient):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, transport=transport, **kwargs)

    async def no_sleep(_seconds):
        return None

    monkeypatch.setattr("connectors.alarm_api.httpx.AsyncClient", MockClient)
    monkeypatch.setattr("connectors.alarm_api.asyncio.sleep", no_sleep)
    result = await AlarmAPIClient("http://test", "secret", retries=1).request(
        "GET", "/health"
    )
    assert result == {"ok": True}
    assert attempts["count"] == 2
