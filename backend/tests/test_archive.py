import pandas as pd
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.simulator.traffic_replay import parse
from ml.external import partitions
from ml.sample import features


def test_groups():
    dev = pd.DataFrame(
        [{**dict.fromkeys(features, float(i)), "label": "normal"} for i in range(20)]
        * 2
    )
    test = dev.iloc[:2].copy()
    test.loc[1, "label"] = "attack"
    a, b, c = partitions(dev, test)
    assert len(a) + len(b) == 36
    assert set(a.src_bytes).isdisjoint(b.src_bytes)
    assert set(c.src_bytes).isdisjoint(set(a.src_bytes) | set(b.src_bytes))


def test_cic():
    row = parse(
        {
            " Flow Duration": "500000",
            "Total Fwd Packets": "5",
            "Total Backward Packets": "1",
            "Total Length of Fwd Packets": "100",
            "Total Length of Bwd Packets": "200",
            "Fwd Packet Length Mean": "20",
            " Label": "BENIGN",
        }
    )
    assert row["duration_s"] == 0.5 and row["label"] == "normal"


def test_archive(monkeypatch, tmp_path):
    monkeypatch.setenv("PG_DB", str(tmp_path / "events.db"))
    with TestClient(app) as c:
        c.post("/threshold", json={"threshold": 0})
        flow = dict.fromkeys(features, 2)
        c.post(
            "/ingest",
            json={"source": "Demo", "flows": [flow, {**flow, "label": "test"}]},
        )
        page = c.get("/alerts?q=demo&limit=1").json()
        assert page[0]["flow"]["label"] == "test"
        assert len(c.get("/alerts", params={"before": page[0]["id"]}).json()) == 1
        assert c.get("/alerts?q=missing").json() == []
        assert c.get("/alerts?minimum=-1").status_code == 422
        assert c.get("/analytics").json() == [
            {"source": "Demo", "flows": 2, "alerts": 2}
        ]
