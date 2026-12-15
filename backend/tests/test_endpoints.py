from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.schemas import Flow


def test_stream(monkeypatch, tmp_path):
    monkeypatch.setenv("PG_DB", str(tmp_path / "db"))
    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
        for flows in [[], [{}], [dict.fromkeys(list(Flow.model_fields)[:-1], 1)] * 257]:
            assert c.post("/ingest", json={"flows": flows}).status_code == 422
        c.post("/threshold", json={"threshold": 0})
        with c.websocket_connect("/ws/telemetry") as ws:
            flow = dict.fromkeys(list(Flow.model_fields)[:-1], 10)
            result = c.post("/ingest", json={"flows": [flow]}).json()
            assert ws.receive_json() == result
            assert c.get("/alerts").json()[0]["top"] == result["events"][0]["top"]
            assert len(c.get("/history").json()) == 2
