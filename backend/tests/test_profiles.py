import numpy as np
from fastapi.testclient import TestClient

from backend.app.main import app
from ml.features import expand
from ml.sample import features


def test_rates():
    x = expand(np.array([[0, 0, 0, 0, 0, 0], [2, 2, 4, 20, 80, 10]], float))
    assert np.isfinite(x).all()
    np.testing.assert_allclose(x[1, 6:], [20, 3, 50, 2, 4])


def test_profiles_reports(monkeypatch, tmp_path):
    monkeypatch.setenv("PG_DB", str(tmp_path / "reports.db"))
    with TestClient(app) as c:
        profiles = c.get("/profiles").json()["profiles"]
        for name in ("vanilla", "residual"):
            p = profiles[name]
            assert p["p90"] <= p["p95"] <= p["p99"]
            assert (
                c.post(
                    "/threshold", json={"model": name, "threshold": p["p95"]}
                ).status_code
                == 200
            )
            row = c.post("/ingest", json={"flows": [dict.fromkeys(features, 1)]}).json()
            assert row["model"] == name and row["threshold"] == p["p95"]
        assert (
            c.post(
                "/threshold", json={"model": "unavailable", "threshold": 1}
            ).status_code
            == 422
        )
        timeline = c.get("/timeline").json()
        assert len(timeline) == 60 and sum(b["flows"] for b in timeline) == 2
        assert len(c.get("/report/csv").text.splitlines()) == 61
        assert c.get("/report/pdf").content.startswith(b"%PDF")
        assert c.get("/report/html").status_code == 404
