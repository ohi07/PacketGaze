import type { Batch, EventRow } from "../types/telemetry";
export function MetricsBar({
  last,
  rows,
  t,
}: {
  last?: Batch;
  rows: EventRow[];
  t: number;
}) {
  let pos = 0,
    neg = 0,
    tp = 0,
    fp = 0,
    count = 0;
  for (const e of rows) {
    const hit = e.score > t;
    if (hit) count++;
    if (!e.flow.label) continue;
    if (e.flow.label === "normal") {
      neg++;
      if (hit) fp++;
    } else {
      pos++;
      if (hit) tp++;
    }
  }
  const pct = (a: number, b: number) =>
    b ? ((100 * a) / b).toFixed(1) + "%" : "—";
  return (
    <section>
      {Object.entries({
        "Flows / sec": last?.fps ?? "—",
        "p95 · ms": last?.p95.toFixed(3) ?? "—",
        "Alert rate": pct(count, rows.length),
        Precision: pct(tp, tp + fp),
        Recall: pct(tp, pos),
        FPR: pct(fp, neg),
      }).map(([k, v]) => (
        <article key={k}>
          <small>{k}</small>
          <strong>{v}</strong>
        </article>
      ))}
    </section>
  );
}
