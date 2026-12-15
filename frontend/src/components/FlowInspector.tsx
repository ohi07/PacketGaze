import type { EventRow } from "../types/telemetry";
export function FlowInspector({ row }: { row?: EventRow }) {
  return (
    <article>
      <h3>Flow inspector</h3>
      {row ? (
        <>
          <small>Squared error · top 3</small>
          {Object.entries(row.top).map(([k, v]) => (
            <p key={k}>
              {k}
              <b>{v.toFixed(4)}</b>
            </p>
          ))}
          <hr />
          <small>Raw features</small>
          {Object.entries(row.flow).map(([k, v]) => (
            <p key={k}>
              {k}
              <b>{v ?? "—"}</b>
            </p>
          ))}
        </>
      ) : (
        "Waiting for alerts"
      )}
    </article>
  );
}
