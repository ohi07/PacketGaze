import json
import os
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .schemas import Alert


class Engine:
    def __init__(self):
        root = Path(os.getenv("PG_ARTIFACTS", "artifacts"))
        m = json.loads((root / "scaler.json").read_text())
        self.log1p = m.get("log1p", False)
        self.keys = m["features"]
        self.threshold = m["threshold"]
        self.center = np.array(m["center"])
        self.scale = np.array(m["scale"])
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(root / "packetgaze.onnx"), opts, providers=["CPUExecutionProvider"]
        )

    def normalize(self, flows):
        a = np.array([[getattr(f, k) for k in self.keys] for f in flows])
        if self.log1p:
            a = np.log1p(a)
        return ((a - self.center) / self.scale).astype("float32")

    def score(self, flows):
        x = self.normalize(flows)
        start = time.perf_counter_ns()
        y = self.session.run(None, {"x": x})[0]
        latency = (time.perf_counter_ns() - start) / 1e6
        errors = (x - y) ** 2
        rows = []
        for flow, e in zip(flows, errors):
            score = float(e.mean())
            rows.append(
                Alert(
                    flow=flow,
                    score=score,
                    flagged=score > self.threshold,
                    top={self.keys[i]: float(e[i]) for i in e.argsort()[:-4:-1]},
                )
            )
        return rows, latency
