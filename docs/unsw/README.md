# External held-out flows (175,341 rows)

Model | PR-AUC | F1 at benign validation p99 | FPR at ≥95% recall
---|---|---|---
Isolation Forest | 0.7846 | 0.0410 | 0.9546
vanilla | 0.7829 | 0.1399 | 0.7442
residual | 0.8110 | 0.1978 | 0.7164

![PR and ROC](curves.svg)

CPU, one thread, 50 warmups and 1000 timed forward passes. Milliseconds, excluding preprocessing and transport.

Batch | Engine | p50 | p95 | p99
---|---|---|---|---
1 | PyTorch | 0.07438 | 0.13786 | 0.98520
1 | ONNX | 0.00963 | 0.01159 | 0.03274
16 | PyTorch | 0.08510 | 0.15415 | 0.63009
16 | ONNX | 0.01340 | 0.02089 | 0.11453
64 | PyTorch | 0.09880 | 0.26505 | 0.87345
64 | ONNX | 0.02621 | 0.04538 | 0.11590
256 | PyTorch | 0.15044 | 0.30762 | 0.52235
256 | ONNX | 0.07552 | 0.14894 | 1.26069

## Reproduction

This experiment uses the [UNSW-NB15 CSV mirror](https://github.com/tichill/UNSW_DATA). Consult the dataset provider for terms. The repository MIT license covers PacketGaze code, not external data. Obtain the two CSVs separately and check the [ordered SHA-256 hashes and counts](split.json). Place both in data/private. The mirror's training file (82,332 rows) is development and its testing file (175,341 rows) is evaluation. Results apply to this assignment only.

From the root in PowerShell after installing requirements:

```powershell
$env:PG_ARTIFACTS = "runs/unsw"
python -m ml.external data/private/UNSW_NB15_training-set.csv data/private/UNSW_NB15_testing-set.csv
python -m ml.benchmark
python -m hypercorn backend.app.main:app
```

In another terminal run python -m backend.simulator.traffic_replay --csv data/private/UNSW_NB15_testing-set.csv. Remove the environment variable before returning to sample training or testing. Use a new directory for each experiment. The external command also accepts labeled CIC-IDS2017 CSV pairs with the headers listed in the root README. Use separate capture days and include both classes in the evaluation file.

We removed 8,801 benign development records whose six feature values appeared in evaluation. This uses evaluation features for overlap control. Identical remaining feature vectors stay together during group splitting. The training set contains 22,559 benign rows. Calibration uses 5,640 separate benign rows. The scaler fits log1p-transformed training features only. The same transform is restored for inference.

This is a row-weighted evaluation with repeated records. Six-feature grouping cannot prove session or host independence. The evaluation set contains 119,341 anomalous rows out of 175,341 (68.1%). Precision depends on prevalence. At the benign p99 cutoff residual F1 was only 0.1978. The 71.64% false-positive rate uses a different operating point selected on the ROC curve for 95% recall. Neither result supports unattended blocking.
