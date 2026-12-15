import type { Batch } from "../types/telemetry";
export function ScoreTimeline({ data, t }: { data: Batch[]; t: number }) {
  const a = data
    .slice(-160)
    .map((b) => Math.max(...b.events.map((e) => e.score)));
  const limit = Math.log1p(Math.max(1, t, ...a));
  const y = (v: number) => 198 - (188 * Math.log1p(v)) / limit;
  return (
    <>
      <h3>
        Peak reconstruction error <small>Log(1 + MSE) · last 160 batches</small>
      </h3>
      <svg
        viewBox="0 0 960 210"
        role="img"
        aria-label="Peak scores and threshold"
      >
        {[10, 57, 104, 151, 198].map((v) => (
          <path key={v} stroke="#263746" d={"M0 " + v + "h960"} />
        ))}
        {a.map((v, i) => (
          <rect
            key={i}
            x={6 * (160 - a.length + i)}
            y={y(v)}
            width="4"
            height={199 - y(v)}
            rx="2"
            fill={v > t ? "#ff9276" : "#46ddbc"}
          />
        ))}
        <path
          stroke="#f8d58f"
          strokeDasharray="6 4"
          d={"M0 " + y(t) + "h960"}
        />
      </svg>
    </>
  );
}
