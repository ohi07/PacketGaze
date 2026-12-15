import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import RobustScaler

from .models import ResidualAutoencoder
from .sample import cfg, features, path

out = Path(os.getenv("PG_ARTIFACTS", "artifacts"))
torch.set_num_threads(1)


def split():
    df = pd.read_csv(path)

    def partition(data, size):
        return train_test_split(
            data, test_size=size, random_state=cfg["seed"], stratify=data.label
        )

    rest, test = partition(df, cfg["test"])
    train, val = partition(rest, cfg["validation"] / (1 - cfg["test"]))
    return train[train.label == "normal"], val, test


def load(name):
    net = ResidualAutoencoder(name == "residual")
    net.load_state_dict(torch.load(out / (name + ".pt"), weights_only=True))
    return net.eval()


def fit(partitions=None):
    out.mkdir(parents=True, exist_ok=True)
    train, val, test = partitions if partitions is not None else split()

    def matrix(df):
        return np.log1p(df[features]) if partitions is not None else df[features]

    scaler = RobustScaler().fit(matrix(train))

    def transform(df):
        return scaler.transform(matrix(df)).astype("float32")

    x = torch.from_numpy(transform(train))
    v = transform(val[val.label == "normal"])
    np.savez(
        out / "sets.npz",
        train=x.numpy(),
        val=v,
        test=transform(test),
        y=(test.label != "normal").to_numpy(),
    )
    for name in ["vanilla", "residual"]:
        torch.manual_seed(cfg["seed"])
        net = ResidualAutoencoder(name == "residual")
        opt = torch.optim.Adam(net.parameters(), lr=0.002)
        for epoch in range(cfg["epochs"]):
            for batch in x[torch.randperm(len(x))].split(128):
                opt.zero_grad()
                loss = (net(batch) - batch).square().mean()
                loss.backward()
                opt.step()
        torch.save(net.state_dict(), out / (name + ".pt"))
    with torch.no_grad():
        errors = ((net(torch.from_numpy(v)).numpy() - v) ** 2).mean(1)
    meta = dict(
        log1p=partitions is not None,
        features=features,
        center=scaler.center_.tolist(),
        scale=scaler.scale_.tolist(),
        threshold=float(np.quantile(errors, 0.99)),
    )
    (out / "scaler.json").write_text(json.dumps(meta))
    print(meta)


if __name__ == "__main__":
    fit()
