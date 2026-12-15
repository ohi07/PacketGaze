import json
import os

import aiosqlite


async def connect():
    db = await aiosqlite.connect(os.getenv("PG_DB", "events.db"))
    await db.executescript("""
 PRAGMA journal_mode=WAL;
 CREATE TABLE IF NOT EXISTS alerts(payload TEXT);
 CREATE TABLE IF NOT EXISTS history(payload TEXT);
 """)
    return db


async def record(db, summary, alerts=()):
    try:
        await db.execute("INSERT INTO history VALUES (?)", (json.dumps(summary),))
        await db.executemany(
            "INSERT INTO alerts VALUES (?)", [(json.dumps(row),) for row in alerts]
        )
        await db.commit()
    except Exception:
        await db.rollback()
        raise


async def recent(db, table):
    async with db.execute(
        f"SELECT payload FROM {table} ORDER BY rowid DESC LIMIT 100"
    ) as cur:
        return [json.loads(row[0]) async for row in cur]


async def search(db, q, minimum, before, limit):
    sql = """
 SELECT rowid,payload FROM alerts
 WHERE rowid < ? AND json_extract(payload,'$.score') >= ?
 AND (instr(lower(json_extract(payload,'$.source')),lower(?))>0
 OR instr(lower(json_extract(payload,'$.flow.label')),lower(?))>0)
 ORDER BY rowid DESC LIMIT ?
 """
    async with db.execute(sql, (before, minimum, q, q, limit)) as cur:
        return [dict(id=i, **json.loads(row)) async for i, row in cur]


async def summary(db, since):
    async with db.execute(
        """
 SELECT json_extract(payload,'$.source'), sum(json_extract(payload,'$.count')),
 sum(json_extract(payload,'$.alerts')) FROM history
 WHERE json_extract(payload,'$.timestamp')>=? AND json_extract(payload,'$.count') IS NOT NULL
 GROUP BY 1 ORDER BY 2 DESC LIMIT 50
 """,
        (since,),
    ) as cur:
        return [{"source": s, "flows": n, "alerts": a} async for s, n, a in cur]


async def timeline(db, now):
    end = int(now // 60)
    start = end - 59
    async with db.execute(
        """
 SELECT CAST(json_extract(payload,'$.timestamp')/60 AS INTEGER) AS minute,
 sum(json_extract(payload,'$.count')),sum(json_extract(payload,'$.alerts'))
 FROM history WHERE json_extract(payload,'$.timestamp') >= ?
 AND json_extract(payload,'$.count') IS NOT NULL GROUP BY minute
 """,
        (start * 60,),
    ) as cur:
        counts = {minute: (n, a) async for minute, n, a in cur}
    return [
        {
            "timestamp": m * 60,
            "flows": counts.get(m, (0, 0))[0],
            "alerts": counts.get(m, (0, 0))[1],
        }
        for m in range(start, end + 1)
    ]
