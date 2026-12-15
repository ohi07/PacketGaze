import argparse
import asyncio
import csv
import itertools
import os
import random
import time

import httpx

from backend.app.schemas import Flow


def parse(row):
    r = {k.strip().lower(): v.strip() for k, v in row.items()}
    if "dur" in r:
        keys = ["dur", "spkts", "dpkts", "sbytes", "dbytes", "smean"]
        label = "normal" if r["label"] == "0" else r.get("attack_cat") or "attack"
    elif "flow duration" in r:
        keys = [
            "flow duration",
            "total fwd packets",
            "total backward packets",
            "total length of fwd packets",
            "total length of bwd packets",
            "fwd packet length mean",
        ]
        label = r["label"]
        r[keys[0]] = float(r[keys[0]]) / 1e6
    else:
        keys = list(Flow.model_fields)[:-1]
        label = r.get("label", "")
    label = label.lower().replace(" ", "")
    return Flow(
        **dict(zip(list(Flow.model_fields)[:-1], map(float, [r[k] for k in keys]))),
        label="normal" if label in ("normal", "benign", "0") else label or None,
    ).model_dump()


async def replay(a):
    if not 100 <= a.rate <= 5000 or not 0 <= a.fraction <= 1:
        raise ValueError("rate 100..5000, fraction 0..1")
    with open(a.csv, encoding="utf-8-sig", errors="replace") as f:
        rows = [parse(row) for row in csv.DictReader(f)]
    normal = [r for r in rows if r["label"] == "normal"]
    attacks = [r for r in rows if a.mode in (r["label"] or "")]
    if not rows or (a.mode != "mixed" and (not normal or not attacks)):
        raise ValueError("Missing rows for requested mode")
    stream = itertools.cycle(rows)
    size = (a.rate + 19) // 20
    async with httpx.AsyncClient(
        auth=("sensor", os.environ["PG_SENSOR"]) if os.getenv("PG_SENSOR") else None,
        trust_env=False,
        http2=True,
        verify=a.ca or True,
    ) as client:
        deadline = time.monotonic()
        while True:
            flows = [
                next(stream)
                if a.mode == "mixed"
                else random.choice(attacks if random.random() < a.fraction else normal)
                for _ in range(size)
            ]
            res = await client.post(
                a.url + "/ingest", json={"flows": flows, "source": "replay/" + a.mode}
            )
            res.raise_for_status()
            deadline = max(deadline + size / a.rate, time.monotonic())
            await asyncio.sleep(deadline - time.monotonic())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--rate", type=int, default=250)
    p.add_argument(
        "--mode",
        choices=["mixed", "normal", "ddos", "portscan", "bruteforce", "exploit"],
        default="mixed",
    )
    p.add_argument("--fraction", type=float, default=0.2)
    p.add_argument("--csv", default="data/sample/sample_flows.csv")
    p.add_argument("--url", default="http://localhost:8000")
    p.add_argument("--ca")
    asyncio.run(replay(p.parse_args()))
