"""Compare calibration choices on a fixed holdout without fitting to it."""

import csv

import numpy as np
import torch
from sklearn.metrics import auc, precision_recall_curve, roc_curve

from .models import baseline
from .train import load, out


@torch.no_grad()
def compare():
    data = np.load(out / "sets.npz")
    y = data["y"]
    forest = baseline().fit(data["train"])
    with (out / "comparison.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "model",
                "profile",
                "threshold",
                "pr_auc",
                "precision",
                "recall",
                "f1",
                "fpr",
                "fpr_at_95_recall",
                "tp",
                "fp",
                "tn",
                "fn",
            ]
        )
        for name in ["forest", "vanilla", "residual"]:
            if name == "forest":

                def score(x):
                    return -forest.score_samples(x)
            else:
                net = load(name)

                def score(x):
                    return ((net(torch.from_numpy(x)).numpy() - x) ** 2).mean(1)

            val = score(data["val"])
            scores = score(data["test"])
            p, r, _ = precision_recall_curve(y, scores)
            area = auc(r, p)
            fp_rate, tp_rate, _ = roc_curve(y, scores, drop_intermediate=False)
            for q in (90, 95, 99):
                cutoff = float(np.percentile(val, q))
                hit = scores > cutoff
                tp, fp, tn, fn = [
                    int(a.sum()) for a in (hit & y, hit & ~y, ~hit & ~y, ~hit & y)
                ]
                values = [
                    area,
                    tp / max(1, tp + fp),
                    tp / (tp + fn),
                    2 * tp / (2 * tp + fp + fn),
                    fp / (fp + tn),
                    fp_rate[tp_rate >= 0.95][0],
                ]
                writer.writerow(
                    [
                        name,
                        f"p{q}",
                        cutoff,
                        *[round(float(x), 5) for x in values],
                        tp,
                        fp,
                        tn,
                        fn,
                    ]
                )


if __name__ == "__main__":
    compare()
