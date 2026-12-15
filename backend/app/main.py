import asyncio
import time
from collections import deque
from contextlib import asynccontextmanager

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from . import database
from .inference import Engine
from .schemas import Batch, Tuning, Window


@asynccontextmanager
async def lifespan(app):
    s = app.state
    s.engine = Engine()
    s.lock = asyncio.Lock()
    s.clients = set()
    s.latencies = deque(maxlen=500)
    s.counts = deque(maxlen=10000)
    s.db = await database.connect()
    try:
        yield
    finally:
        await s.db.close()


app = FastAPI(lifespan=lifespan)
state = app.state


@app.get("/health")
async def health():
    return {"status": "ready", "threshold": state.engine.threshold}


@app.post("/threshold")
async def tune(t: Tuning):
    async with state.lock:
        await database.record(
            state.db,
            {"timestamp": time.time(), "threshold": t.threshold, "action": "tune"},
        )
        state.engine.threshold = t.threshold
    return t


@app.post("/ingest")
async def ingest(batch: Batch) -> Window:
    async with state.lock:
        events, ms = await asyncio.to_thread(state.engine.score, batch.flows)
        state.latencies.append(ms)
        now = time.monotonic()
        state.counts.append((now, len(events)))
        while state.counts[0][0] < now - 1:
            state.counts.popleft()
        window = Window(
            timestamp=time.time(),
            source=batch.source,
            events=events,
            threshold=state.engine.threshold,
            fps=sum(n for _, n in state.counts),
            p95=float(np.percentile(state.latencies, 95)),
        )
        meta = window.model_dump(exclude={"events"})
        alerts = [{**meta, **e.model_dump()} for e in events if e.flagged]
        await database.record(
            state.db, {**meta, "count": len(events), "alerts": len(alerts)}, alerts
        )
        payload = window.model_dump_json()
        for q in state.clients:
            if q.full():
                q.get_nowait()
            q.put_nowait(payload)
        return window


@app.get("/alerts")
async def alerts():
    return await database.recent(state.db, "alerts")


@app.get("/history")
async def history():
    return await database.recent(state.db, "history")


@app.websocket("/ws/telemetry")
async def telemetry(ws: WebSocket):
    await ws.accept()
    q = asyncio.Queue(8)
    state.clients.add(q)

    async def send():
        while True:
            await ws.send_text(await q.get())

    task = asyncio.create_task(send())
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        state.clients.discard(q)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
