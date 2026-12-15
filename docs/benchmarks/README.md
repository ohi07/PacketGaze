# Synthetic held-out flows (1,000 rows)

Model | PR-AUC | F1 at benign validation p99 | FPR at ≥95% recall
---|---|---|---
Isolation Forest | 0.7193 | 0.3061 | 0.5405
vanilla | 0.6922 | 0.6235 | 0.7869
residual | 0.7061 | 0.6009 | 0.8393

![PR and ROC](curves.svg)

CPU, one thread, 50 warmups and 1000 timed forward passes. Milliseconds, excluding preprocessing and transport.

Batch | Engine | p50 | p95 | p99
---|---|---|---|---
1 | PyTorch | 0.07492 | 0.12402 | 0.28437
1 | ONNX | 0.00962 | 0.01329 | 0.04668
16 | PyTorch | 0.08727 | 0.18763 | 0.82602
16 | ONNX | 0.01334 | 0.01872 | 0.06070
64 | PyTorch | 0.10050 | 0.19299 | 0.48918
64 | ONNX | 0.02612 | 0.04176 | 0.09766
256 | PyTorch | 0.15368 | 0.33170 | 0.85750
256 | ONNX | 0.07573 | 0.17470 | 0.34931
