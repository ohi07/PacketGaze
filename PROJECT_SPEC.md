# PacketGaze — Real-Time Network Telemetry & Deep Anomaly Detection Engine

[ohi07/PacketGaze](https://github.com/ohi07/PacketGaze) · Abdur Rahman Ohi (@ohi07)

## Acceptance criteria and build order

1. Python 3.11+ ML core. Split 5,000 stratified sample flows before fitting RobustScaler and all models exclusively on benign training rows. Save scaler and PyTorch weights. Export dynamic-batch residual autoencoder to ONNX and verify absolute parity within 1e-5.
2. Stream replay or live JSON batches via async HTTP/2 to FastAPI. Support UNSW-NB15 and CIC-IDS2017, 100–5,000 flows/s and labeled DDoS, PortScan, brute force and exploit injection. Validate with Pydantic v2, window batches, score float32 reconstruction MSE and attribute three largest squared errors. Target ONNX p95 below 3 ms per batch. Persist alerts, audit and replay history in async SQLite. Expose /health, /ingest, /alerts and /ws/telemetry.
3. React + TypeScript console with reconnect, 500-window ring, score timeline, live threshold, precision, FPR, recall, throughput, alert rate, p95 and feature inspection.
4. Compare Isolation Forest, vanilla and residual autoencoders on PR-AUC, F1 and FPR at 95% recall. Plot PR/ROC and compare CPU eager and ONNX p50/p95/p99 at batches 1/16/64/256. Provide demo GIF, Docker Compose, Make targets, README and CI for Ruff, Pytest and TypeScript.
