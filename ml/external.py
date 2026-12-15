"""Train a separate model from explicit development and evaluation CSVs."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from backend.simulator.traffic_replay import parse

from .export_onnx import export
from .sample import cfg, features
from .train import fit, out


def read(path):
    with path.open(encoding="utf-8-sig", errors="replace") as f:
        frame = pd.DataFrame.from_records(parse(row) for row in csv.DictReader(f))
    if frame.empty or frame.label.isna().any():
        raise ValueError("Every external row requires a label")
    return frame


def partitions(dev, test):
    if (test.label == "normal").nunique() != 2:
        raise ValueError("Evaluation needs both benign and anomalous rows")

    def groups(frame):
        return pd.util.hash_pandas_object(frame[features], index=False)

    benign = dev[(dev.label == "normal") & ~groups(dev).isin(groups(test))]
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=cfg["seed"])
    train, val = next(splitter.split(benign, groups=groups(benign)))
    return benign.iloc[train], benign.iloc[val], test


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("development", type=Path)
    p.add_argument("evaluation", type=Path)
    p.add_argument("--extended", action="store_true")
    p.add_argument("--denoise", action="store_true")
    a = p.parse_args()
    if out.resolve() == Path("artifacts").resolve():
        p.error("Set PG_ARTIFACTS to a separate directory for this experiment")
    dev, test = read(a.development), read(a.evaluation)
    parts = partitions(dev, test)
    info = {
        "input_sha256": [
            hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (a.development, a.evaluation)
        ],
        "development": len(dev),
        "benign_before_filter": int((dev.label == "normal").sum()),
        "train": len(parts[0]),
        "validation": len(parts[1]),
        "evaluation": len(test),
        "evaluation_benign": int((test.label == "normal").sum()),
    }
    print(info, flush=True)
    fit(parts, extended=a.extended, noise=0.1 if a.denoise else 0.0)
    export()
    (out / "split.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
