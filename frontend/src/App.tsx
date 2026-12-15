import { Hourly } from "./components/Hourly";
import { Profiles } from "./components/Profiles";
import { Archive } from "./components/Archive";
import { createRoot } from "react-dom/client";
import { useState } from "react";
import { useStream } from "./hooks/useStream";
import { FlowInspector } from "./components/FlowInspector";
import { MetricsBar } from "./components/MetricsBar";
import { ThresholdTuner } from "./components/ThresholdTuner";
import { ScoreTimeline } from "./components/ScoreTimeline";
import type { EventRow } from "./types/telemetry";
import "./style.css";
function App() {
  const { data, online } = useStream();
  const [draft, set] = useState<number | null>(null),
    [picked, pick] = useState<EventRow>();
  const last = data.at(-1),
    live = last?.threshold ?? 0.338,
    t = draft ?? live;
  const rows = data.slice(-100).flatMap((b) => b.events);
  const alerts = rows
    .filter((e) => e.score > t)
    .reverse()
    .slice(0, 8);
  return (
    <main>
      <header>
        <b>{online ? "● Connected" : "○ Reconnecting"}</b>
        <h2>◈ PacketGaze</h2>
      </header>
      <small>
        {last?.source ?? "Awaiting telemetry"} · Last 100 batches · Labeled
        metrics only
      </small>
      <Archive />
      <Hourly />
      <MetricsBar last={last} rows={rows} t={t} />
      <article>
        <Profiles
          active={last?.model ?? ""}
          clear={() => {
            set(null);
            pick(undefined);
          }}
        />
        <ScoreTimeline data={data} t={t} />
        <ThresholdTuner key={last?.model} t={t} set={set} live={live} />
      </article>
      <aside>
        <article>
          <h3>
            Recent anomalies{" "}
            <small>{picked ? "Inspection pinned" : "Select a flow"}</small>
          </h3>
          {picked && (
            <button onClick={() => pick(undefined)}>Follow latest</button>
          )}
          {alerts.map((e, i) => (
            <button className="row" key={i} onClick={() => pick(e)}>
              <span>{e.flow.label ?? "Unlabeled"}</span>
              <span>{Object.keys(e.top)[0]}</span>
              <em>{e.score.toFixed(4)}</em>
            </button>
          ))}
          {!alerts.length && "No scores above threshold"}
        </article>
        <FlowInspector row={picked ?? alerts[0]} />
      </aside>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
