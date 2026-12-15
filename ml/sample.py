from pathlib import Path

import numpy as np
import pandas as pd
import yaml

cfg = yaml.safe_load(Path("ml/configs/model_config.yaml").read_text())
features = cfg["features"]
path = "data/sample/sample_flows.csv"

if __name__ == "__main__":
    r = np.random.default_rng(cfg["seed"])
    labels = np.repeat(
        ["normal", "ddos", "portscan", "bruteforce", "exploit"],
        [4200, 200, 200, 200, 200],
    )
    n = len(labels)
    a = r.poisson(15, n) + 1
    b = r.poisson(a * 0.8) + 1
    d = r.gamma(3, 0.1, n)
    m = r.uniform(120, 800, n)
    a[labels == "ddos"] += r.integers(10, 80, 200)
    b[labels == "portscan"] = 0
    d[labels == "bruteforce"] *= 4
    m[labels == "exploit"] *= 2
    frame = pd.DataFrame(
        dict(
            zip(
                features,
                [d, a, b, (a * m).round(), (b * r.uniform(300, 1400, n)).round(), m],
            )
        )
    )
    frame["label"] = labels
    frame.sample(frac=1, random_state=42).to_csv(path, index=False, float_format="%.5f")
