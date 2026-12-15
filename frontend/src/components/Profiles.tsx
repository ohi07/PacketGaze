import { useEffect, useState } from "react";
type Config = {
  comparison: Record<string, string>[];
  model: string;
  profiles: Record<string, Record<string, number>>;
  threshold: number;
};
export function Profiles({
  active,
  clear,
}: {
  active: string;
  clear: () => void;
}) {
  const [cfg, set] = useState<Config>(),
    [model, choose] = useState(""),
    [q, profile] = useState("p99"),
    [status, msg] = useState("");
  useEffect(() => {
    if (active)
      fetch("/profiles")
        .then((r) => {
          if (!r.ok) throw Error();
          return r.json();
        })
        .then((v: Config) => {
          set(v);
          choose(v.model);
        })
        .catch(() => msg("Profiles unavailable"));
  }, [active]);
  const value = cfg?.profiles[model]?.[q];
  async function apply() {
    try {
      const r = await fetch("/threshold", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model, threshold: value }),
      });
      if (!r.ok) throw Error();
      clear();
      msg("Profile applied");
    } catch {
      msg("Operator access required or service unavailable");
    }
  }
  return (
    <>
      <div className="controls">
        <small>Live · {active || "waiting"}</small>
        <select
          aria-label="Model"
          value={model}
          onChange={(e) => {
            choose(e.target.value);
            msg("");
          }}
        >
          {Object.keys(cfg?.profiles ?? {}).map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
        <select
          aria-label="Calibration"
          value={q}
          onChange={(e) => {
            profile(e.target.value);
            msg("");
          }}
        >
          {Object.keys(cfg?.profiles[model] ?? {}).map((k) => (
            <option key={k} value={k}>
              Benign {k}
            </option>
          ))}
        </select>
        <small>τ {value?.toPrecision(5) ?? "—"}</small>
        <button disabled={value === undefined} onClick={apply}>
          Apply profile
        </button>
        <small>{status}</small>
      </div>
      {cfg?.comparison?.length ? (
        <details>
          <summary>Holdout comparison · {q} calibration</summary>
          <table>
            <thead>
              <tr>
                {["Model", "PR-AUC", "Precision", "Recall", "F1", "FPR"].map(
                  (k) => (
                    <th key={k}>{k}</th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {cfg.comparison
                .filter((r) => r.profile === q)
                .map((r) => (
                  <tr key={r.model}>
                    <td>{r.model}</td>
                    {["pr_auc", "precision", "recall", "f1", "fpr"].map((k) => (
                      <td key={k}>{Number(r[k]).toFixed(4)}</td>
                    ))}
                  </tr>
                ))}
            </tbody>
          </table>
          <small>
            Offline scores for the selected percentile. Forest is a benchmark
            only.
          </small>
        </details>
      ) : null}
    </>
  );
}
