import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from backend.app.main import app


def test_access(monkeypatch, tmp_path):
    monkeypatch.setenv("PG_DB", str(tmp_path / "auth.db"))
    for role in ("viewer", "operator", "sensor"):
        monkeypatch.setenv("PG_" + role.upper(), role + "-test")
    monkeypatch.setattr(app, "middleware_stack", None)
    with TestClient(app) as c:
        viewer = ("viewer", "viewer-test")
        operator = ("operator", "operator-test")
        sensor = ("sensor", "sensor-test")
        assert c.get("/alerts").status_code == 401
        assert c.get("/alerts", auth=viewer).status_code == 200
        assert c.get("/analytics", auth=sensor).status_code == 403
        assert (
            c.post("/threshold", auth=viewer, json={"threshold": 1}).status_code == 403
        )
        assert (
            c.post("/threshold", auth=operator, json={"threshold": 1}).status_code
            == 200
        )
        assert c.post("/ingest", auth=viewer, json={}).status_code == 403
        assert c.post("/ingest", auth=sensor, json={}).status_code == 422
        with pytest.raises(WebSocketDisconnect), c.websocket_connect("/ws/telemetry"):
            pass
