# PacketGaze

[MIT License](LICENSE) · [Contributing](CONTRIBUTING.md) · [CI](https://github.com/ohi07/PacketGaze/actions)

**Real-time network flow anomaly scoring** · [Abdur Rahman Ohi](https://github.com/ohi07)

PacketGaze turns flow summaries into a live investigation console. Pin a suspicious flow, inspect its three largest reconstruction errors, and preview how a different threshold changes precision, recall and false positives before applying it to incoming batches.

![Live console with mixed synthetic telemetry](docs/benchmarks/demo.gif)

## Run locally

With Docker Compose v2, from the repository root:

```sh
docker compose up --build
```

Open [the console](http://localhost:5173) and [API docs](http://localhost:8000/docs). The build trains the model on CPU and checks ONNX parity. No dataset download or API key is required. Set MODE and RATE in your shell to change the default mixed replay at 250 flows/s. Stop with docker compose down. The state volume retains alerts and history.

### Native development

Use Python 3.12 (target 3.11+), Node 22 and a virtual environment. Run these commands from the project root.

```sh
python -m pip install -r requirements.txt
python -m ml.train
python -m ml.export_onnx
python -m hypercorn backend.app.main:app
```

In two additional terminals, run the replay and UI separately.

```sh
python -m backend.simulator.traffic_replay --rate 250 --mode mixed
```

```sh
cd frontend
npm ci
npm run dev
```

The CLI reads CSV records into memory. Mixed mode cycles through them in order. Normal samples benign rows. Modes ddos, portscan, bruteforce and exploit sample matching labels into a benign stream at --fraction 0.2 by default. Only telemetry JSON goes to the configured API. Use --csv for another file. Target rates range from 100 to 5000 flows/s.

### Live telemetry

POST /ingest accepts 1–256 flows per request. Example body:

```json
{"source":"sensor-01","flows":[{"duration_s":0.2,"src_packets":12,"dst_packets":10,"src_bytes":3600,"dst_bytes":8200,"src_mean":300}]}
```

Omit label for unknown truth. Use normal for benign and another nonempty label for anomalies. The label never enters the network. CSV adapters map UNSW-NB15 train/test headers (dur, spkts, dpkts, sbytes, dbytes, smean) and CIC-IDS2017 MachineLearningCSV headers, converting microseconds to seconds. Check column names and clean missing or invalid values first. See the UNSW experiment below. CIC support has only been tested on a fixture.

Replay batches approximately 50 ms of records per request. The server scores each request once, tracks throughput over a sliding second and computes inference p95 over 500 batches. Local Compose uses HTTP/1.1. For HTTP/2, start Hypercorn with --certfile and --keyfile and pass an HTTPS --url and trusted --ca file to replay.

- GET /health reports readiness and the current threshold.
- GET /alerts and /history return the latest 100 persisted alerts and audit entries respectively.
- POST /threshold accepts {"threshold":0.35}. Updates affect subsequent batches and reset on restart.
- /ws/telemetry streams complete scored windows. Slow clients drop their oldest queued windows after eight. React retains 500 windows, charts 160 and calculates metrics over 100. Undefined rates display a dash.

## Evidence and limitations

[Benchmark tables and curves](docs/benchmarks/README.md) · [Project specification](PROJECT_SPEC.md)

The bundled 5,000 records are synthetic, with 4,200 benign and 200 per anomaly class. Regenerate with python -m ml.sample. Stratified 60/20/20 splits precede fitting. Only the 2,520 benign training examples fit the RobustScaler and models. The default threshold is the 99th percentile of benign validation MSE. Reconstruction errors identify unusual features without establishing cause. Replay includes training rows, so use the held-out benchmark for comparisons.

- ONNX CPU p95 was 0.175 ms at batch 256 versus 0.332 ms eager, excluding transport, scaling and storage. Absolute parity passed at 1e-5.
- A short local TLS HTTP/2 run processed 173 batches of 250 at approximately 5,013 flows/s between first and last timestamps. Inference p95 was 0.452 ms. This run had no dashboard subscriber.
- Isolation Forest led PR-AUC (0.7193), while vanilla led F1 (0.6235). Residual F1 was 0.6009 and its FPR reached 83.93% at 95% recall. Real deployment needs representative benign training, grouped or time-based holdouts, recalibration and further model evaluation.

Use make train, make benchmark, make test or make up. Without Make, run python -m ml.benchmark after export, ruff check ml backend, python -m pytest -q and npm run build in frontend after npm ci.

Keep this single-worker prototype on a trusted local machine. Authentication is opt-in. It lacks retention limits and distributed state. SQLite grows with each batch. Use sanitized flows, add access controls and set retention before connecting operational data.

## v0.2 · Investigation and evaluation

Open **Alert archive & source activity** and press Search for the latest 20 saved alerts. Filter by source or label substring and minimum score, inspect feature contributions, or page backward. The last-hour overview counts all sources independently of search filters (up to 50 sources). GET /alerts supports q, minimum, before (exclusive alert ID) and limit. GET /analytics supports minutes from 1 to 1440.

[UNSW-NB15 report and PowerShell reproduction](docs/unsw/README.md) includes real-flow results, separate model artifacts and overlap checks. Residual PR-AUC reached 0.8110, but F1 was only 0.1978 at the default calibration. The bundled demo continues to use synthetic data.

### Optional local access roles

By default authentication is off. For Compose set PG_VIEWER, PG_OPERATOR and PG_SENSOR to three distinct strong passwords in an untracked root .env file before starting. For native use export all three in the API process and PG_SENSOR in the replay process. The console prompts for HTTP Basic credentials on connection. Reload if login is canceled. The health endpoint and static console shell remain public.

| Username | Permissions |
|---|---|
| viewer | Read telemetry, alerts, history and analytics |
| operator | Viewer permissions plus threshold changes |
| sensor | Submit flow batches |

Keep the demo on loopback. Use TLS for any nonlocal transport. Each role shares one password. This does not provide individual attribution or password management.
