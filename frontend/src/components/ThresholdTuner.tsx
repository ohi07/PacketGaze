import { useState } from "react";
export function ThresholdTuner({
  t,
  set,
  live,
}: {
  t: number;
  set: (n: number | null) => void;
  live: number;
}) {
  const [error, msg] = useState("");
  async function apply() {
    try {
      const r = await fetch("/threshold", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ threshold: t }),
      });
      if (!r.ok) throw Error();
      msg("Applied");
      set(null);
    } catch {
      msg("Could not apply");
    }
  }
  return (
    <footer>
      <label>Threshold τ &nbsp; {t.toPrecision(5)}</label>
      <input
        aria-label="Threshold"
        type="range"
        min="0"
        max={Math.max(0.001, live * 4, t)}
        step="any"
        value={t}
        onChange={(e) => {
          set(+e.target.value);
          msg("Preview");
        }}
      />
      <small>{error}</small>
      <button onClick={apply}>Apply live</button>
    </footer>
  );
}
