import { useState } from "react";
type Minute = { timestamp: number; flows: number; alerts: number };
export function Hourly() {
  const [bins, set] = useState<Minute[]>([]),
    [status, message] = useState("");
  async function refresh() {
    message("Loading…");
    try {
      const r = await fetch("/timeline");
      if (!r.ok) throw Error();
      set(await r.json());
      message("");
    } catch {
      message("Could not load history");
    }
  }
  const max = Math.max(1, ...bins.map((b) => b.flows));
  return (
    <details
      onToggle={(e) => {
        if (e.currentTarget.open) void refresh();
      }}
    >
      <summary>Hourly activity &amp; reports</summary>
      <div className="controls">
        <button onClick={refresh}>Refresh</button>
        <a href="/report/csv" download>
          Download CSV
        </a>
        <a href="/report/pdf" download>
          Download PDF
        </a>
        {status}
      </div>
      <small>
        All sources · flows per minute in teal · alerts in coral · current
        minute partial
      </small>
      <svg
        viewBox="0 0 960 138"
        role="img"
        aria-label="Flow and alert counts by minute"
      >
        {bins.map((b, i) => (
          <g key={b.timestamp}>
            <title>
              {new Date(b.timestamp * 1000).toLocaleTimeString()} · {b.flows}{" "}
              flows · {b.alerts} alerts
            </title>
            <rect
              x={i * 16}
              y={112 - (106 * b.flows) / max}
              width="13"
              height={(106 * b.flows) / max + 1}
              fill="#48c9b0"
            />
            <rect
              x={i * 16}
              y={112 - (106 * b.alerts) / max}
              width="13"
              height={(106 * b.alerts) / max}
              fill="#ff9276"
            />
            {i % 10 === 0 && (
              <text x={i * 16} y="133" fill="#94a9bd" fontSize="13">
                {new Date(b.timestamp * 1000).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </text>
            )}
          </g>
        ))}
      </svg>
    </details>
  );
}
