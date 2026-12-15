import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import auc, f1_score, precision_recall_curve, roc_curve

from .export_onnx import session
from .models import baseline
from .train import load, out

external = (out / "split.json").exists()
dest = out / "report" if external else Path("docs/benchmarks")
dest.mkdir(exist_ok=True, parents=True)
sets = np.load(out / "sets.npz")
y = sets["y"]
forest = baseline().fit(sets["train"])
torch.set_num_threads(1)
torch.set_grad_enabled(False)
report = [
    f"# External held-out flows ({len(y):,} rows)"
    if external
    else "# Synthetic held-out flows (1,000 rows)",
    "",
    "Model | PR-AUC | F1 at benign validation p99 | FPR at ≥95% recall",
    "---|---|---|---",
]
fig, (pr, roc) = plt.subplots(1, 2, figsize=(10, 4))
for name in ["Isolation Forest", "vanilla", "residual"]:

    def score(x):
        if name == "Isolation Forest":
            return -forest.score_samples(x)
        return ((load(name)(torch.from_numpy(x)).numpy() - x) ** 2).mean(1)

    scores = score(sets["test"])
    t = np.quantile(score(sets["val"]), 0.99)
    p, r, _ = precision_recall_curve(y, scores)
    f, h, _ = roc_curve(y, scores, drop_intermediate=False)
    report.append(
        f"{name} | {auc(r, p):.4f} | {f1_score(y, scores > t):.4f} | {f[h >= 0.95][0]:.4f}"
    )
    pr.plot(r, p, label=name)
    roc.plot(f, h, label=name)
pr.set(xlabel="Recall", ylabel="Precision")
roc.set(xlabel="False positive rate", ylabel="True positive rate")
for ax in [pr, roc]:
    ax.legend()
fig.tight_layout()
fig.savefig(dest / "curves.svg")
report += [
    "",
    "![PR and ROC](curves.svg)",
    "",
    "CPU, one thread, 50 warmups and 1000 timed forward passes. Milliseconds, excluding preprocessing and transport.",
    "",
    "Batch | Engine | p50 | p95 | p99",
    "---|---|---|---|---",
]
net = load("residual")
s = session()
for b in [1, 16, 64, 256]:
    x = sets["test"][:b]
    tensor = torch.from_numpy(x)
    for name, run in [
        ("PyTorch", lambda: net(tensor)),
        ("ONNX", lambda: s.run(None, {"x": x})),
    ]:
        times = []
        for i in range(1050):
            start = time.perf_counter_ns()
            run()
            times.append((time.perf_counter_ns() - start) / 1e6)
        report.append(
            f"{b} | {name} | "
            + " | ".join(f"{v:.5f}" for v in np.percentile(times[50:], [50, 95, 99]))
        )
(dest / "README.md").write_text("\n".join(report) + "\n")
print(*report, sep="\n")
