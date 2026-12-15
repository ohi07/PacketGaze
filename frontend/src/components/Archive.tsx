import { useState } from "react";
import type { EventRow } from "../types/telemetry";
import { FlowInspector } from "./FlowInspector";
type Stored = EventRow & {
  model?: string;
  id: number;
  source: string;
  timestamp: number;
};
type Summary = { source: string; flows: number; alerts: number };
export function Archive() {
  const [items, rows] = useState<Stored[]>([]),
    [stats, update] = useState<Summary[]>([]),
    [selected, pick] = useState<Stored>(),
    [status, set] = useState(""),
    [query, save] = useState("");
  async function load(params: string, before?: number) {
    set("Searching…");
    try {
      const [a, b] = await Promise.all([
        fetch(
          "/alerts?limit=20&" + params + (before ? "&before=" + before : ""),
        ),
        fetch("/analytics?minutes=60"),
      ]);
      if (!a.ok || !b.ok) throw Error();
      const result: Stored[] = await a.json();
      update(await b.json());
      rows(result);
      pick(result[0]);
      save(params);
      set(result.length ? "" : "No matching alerts");
    } catch {
      set("Search unavailable");
    }
  }
  return (
    <details>
      <summary>Alert archive &amp; source activity</summary>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          void load(
            new URLSearchParams({
              q: String(f.get("q")),
              minimum: String(f.get("minimum") || 0),
            }).toString(),
          );
        }}
      >
        <input
          name="q"
          maxLength={100}
          placeholder="Source or label"
          aria-label="Source or label"
        />
        <input
          name="minimum"
          type="number"
          min="0"
          step="any"
          placeholder="Minimum score"
          aria-label="Minimum score"
        />
        <button disabled={status === "Searching…"}>Search</button> {status}
      </form>
      {stats.length > 0 && (
        <>
          <h3>Last hour · all sources</h3>
          {stats.map((s) => (
            <p key={s.source}>
              {s.source} · {s.alerts} alerts / {s.flows} flows
            </p>
          ))}
        </>
      )}
      {items.length > 0 && (
        <aside>
          <article>
            {items.map((item) => (
              <button key={item.id} className="row" onClick={() => pick(item)}>
                <span>{new Date(item.timestamp * 1000).toLocaleString()}</span>
                <span>
                  {item.source} · {item.model ?? "residual"} ·{" "}
                  {item.flow.label ?? "—"}
                </span>
                <em>{item.score.toFixed(4)}</em>
              </button>
            ))}
            {items.length === 20 && (
              <button
                disabled={status === "Searching…"}
                onClick={() => load(query, items.at(-1)?.id)}
              >
                Older alerts
              </button>
            )}
          </article>
          <FlowInspector row={selected} />
        </aside>
      )}
    </details>
  );
}
