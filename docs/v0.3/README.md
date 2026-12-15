# PacketGaze v0.3 evaluation

These are exploratory results on reused evaluation splits. Thresholds are precomputed from benign validation errors only. They are not tuned on test labels. An unseen network and fresh capture periods are needed before claiming generalization.

## Residual autoencoder results

PR-AUC measures ranking. The remaining columns use the 99th percentile of clean validation reconstruction errors. Each CSV also reports p90 and p95, the confusion counts and a separate ROC operating point at 95% recall.

Dataset | Experiment and full CSV | PR-AUC | Precision | Recall | F1 | False positive rate
---|---|---:|---:|---:|---:|---:
UNSW | [base](unsw-base.csv) | 0.81096 | 0.91861 | 0.11084 | 0.19782 | 0.02093
UNSW | [extended](unsw-extended.csv) | 0.79486 | 0.67856 | 0.08811 | 0.15597 | 0.08895
UNSW | [denoise](unsw-denoise.csv) | 0.83739 | 0.9024 | 0.0956 | 0.17288 | 0.02204
CIC | [base](cic-base.csv) | 0.73269 | 0.69392 | 0.49843 | 0.58015 | 0.28805
CIC | [extended](cic-extended.csv) | 0.60797 | 0.70715 | 0.60421 | 0.65164 | 0.32784
CIC | [denoise](cic-denoise.csv) | 0.6704 | 0.58708 | 0.33265 | 0.42467 | 0.30654

## Interpreting the results

On UNSW, denoising improved PR-AUC from 0.8110 to 0.8374 and reduced FPR at 95% recall from 71.64% to 63.07%. At p99 it missed more anomalous rows. Lowering the original six-feature model to p90 raised F1 to 0.6406 while increasing FPR from 2.09% to 30.85%. A benign calibration percentile does not guarantee the same false-positive rate in a new capture.

On CIC, the original p99 model flagged 28.81% of benign Friday flows. Behavior differed substantially from Monday calibration. The Friday sample covers a single afternoon with DDoS labels. It cannot represent the entire CIC corpus. Do not use these cutoffs for automatic blocking.

## Data and reproduction

Use the [UNSW file assignments and hashes](../unsw/README.md) from v0.2. For CIC-IDS2017 use the [CSV mirror](https://www.kaggle.com/datasets/chethuhn/network-intrusion-dataset) and the two filenames below. External data retains its own terms. Raw traffic, third-party datasets and trained weights are excluded from this repository.

The CIC preparation script rejected 15 Monday rows and two Friday rows with negative durations. It sampled 50,000 valid Monday records using seed 42. After removing exact six-input overlap with Friday, 30,751 benign records trained the models and 7,616 calibrated them. Friday evaluation used all 225,743 valid records, including 128,027 labeled DDoS. See [prepared hashes](cic-split.json). Overlap removal uses evaluation features. Grouping equal inputs cannot ensure host or session independence.

Run from the repository root in PowerShell with the native dependencies installed. Put the CSVs in data/private first.

```powershell
python -m ml.prepare_cic data/private/Monday-WorkingHours.pcap_ISCX.csv data/private/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
foreach ($dataset in @("unsw","cic")) {
    $pair = @("data/private/UNSW_NB15_training-set.csv","data/private/UNSW_NB15_testing-set.csv")
    if ($dataset -eq "cic") { $pair = @("data/private/monday.csv","data/private/friday.csv") }
    foreach ($variant in @("base","extended","denoise")) {
        $env:PG_ARTIFACTS = "runs/$dataset-$variant"
        $flags = @()
        if ($variant -ne "base") { $flags = @("--$variant") }
        python -m ml.external @pair @flags
        if ($LASTEXITCODE) { throw "Training or parity failed" }
        python -m ml.compare
        if ($LASTEXITCODE) { throw "Comparison failed" }
    }
}
Remove-Item Env:PG_ARTIFACTS
```

The extended variant adds reverse mean packet size, packet and byte rates, and reverse-to-forward packet and byte ratios before log1p scaling. Rate denominators have a 1 ms floor. Count and byte denominators have a floor of one. Denoising instead preserves six inputs and adds Gaussian noise with standard deviation 0.1 after robust scaling during training only. Targets remain clean. Forest operates on unchanged inputs for the denoising comparison. Each experiment uses one seed. Set PG_ARTIFACTS to a completed run before starting the native API to serve its models.
