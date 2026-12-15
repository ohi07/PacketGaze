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
