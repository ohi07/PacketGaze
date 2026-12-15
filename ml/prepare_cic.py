"""Prepare the Monday and Friday DDoS CSVs for a reproducible cross-day test."""

import sys
from pathlib import Path

import pandas as pd


def prepare(path, target, limit=None):
    columns = [
        "flow duration",
        "total fwd packets",
        "total backward packets",
        "total length of fwd packets",
        "total length of bwd packets",
        "fwd packet length mean",
        "label",
    ]
    df = pd.read_csv(
        path, encoding="latin1", usecols=lambda k: k.strip().lower() in columns
    )
    df.columns = df.columns.str.strip().str.lower()
    valid = df.loc[df[columns[:-1]].ge(0).all(axis=1), columns]
    print(target, len(df), "excluded", len(df) - len(valid))
    if limit:
        valid = valid.sample(n=limit, random_state=42)
    valid.to_csv(target, index=False, lineterminator="\n")


if __name__ == "__main__":
    root = Path("data/private")
    root.mkdir(exist_ok=True, parents=True)
    prepare(sys.argv[1], root / "monday.csv", 50000)
    prepare(sys.argv[2], root / "friday.csv")
