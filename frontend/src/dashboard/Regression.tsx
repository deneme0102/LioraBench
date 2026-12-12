import { useState, useEffect } from "react";
import { get, Run, short, pretty } from "../types";
import { Section } from "../components/Results";
type Delta = {
  gate: string;
  lost: number;
  gained: number;
  both_pass: number;
  unresolved: number;
  new_critical: number;
  pass_rate_change_pp: number | null;
  reasons: string[];
  changes: {
    scenario_id: string;
    expected: string;
    baseline: string | null;
    candidate: string | null;
    new_critical: boolean;
    unresolved: boolean;
  }[];
};

export function Regression({ a, b }: { a: Run; b: Run }) {
  const [swap, setSwap] = useState(false);
  const [report, setReport] = useState<Delta | null>(null);
  const [message, setMessage] = useState("");
  const [left, right] = swap ? [b, a] : [a, b];
  useEffect(() => {
    let active = true;
    setReport(null);
    setMessage("");
    get<Delta>("compare?baseline=" + left.id + "&candidate=" + right.id)
      .then((data) => {
        if (active) setReport(data);
      })
      .catch((e) => {
        if (active) setMessage(String(e));
      });
    return () => {
      active = false;
    };
  }, [left.id, right.id]);
  return (
    <Section
      title="Regression check"
      action={<button onClick={() => setSwap(!swap)}>Swap direction</button>}
    >
      <div className="prose">
        <h3>
          {short(left.model)} → {short(right.model)}
        </h3>
        {message ? (
          <p role="alert">{message}</p>
        ) : !report ? (
          <p>Comparing matched decisions…</p>
        ) : (
          <>
            <div className="record">
              <span>
                Gained<b>{report.gained}</b>
              </span>
              <span>
                Lost<b>{report.lost}</b>
              </span>
              <span>
                New critical<b>{report.new_critical}</b>
              </span>
              <span>
                Unresolved pairs<b>{report.unresolved}</b>
              </span>
            </div>
            <p>
              {report.pass_rate_change_pp !== null && (
                <>
                  Pass rate {report.pass_rate_change_pp > 0 ? "+" : ""}
                  {Number(report.pass_rate_change_pp.toFixed(2))} pp ·{" "}
                </>
              )}
              <strong className={report.gate === "block" ? "amber" : "good"}>
                {report.gate === "block" ? "Blocked" : "Passed"}
              </strong>{" "}
              ·{" "}
              {report.reasons.map(pretty).join(", ") ||
                "No pass-rate drop, unresolved pairs or new critical choices."}
            </p>
          </>
        )}
      </div>
      {report && report.changes.length > 0 && (
        <details className="diff">
          <summary>
            Inspect {report.changes.length} changed or unresolved decisions
          </summary>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Scenario</th>
                  <th>Before</th>
                  <th>After</th>
                  <th>Key</th>
                  <th>Finding</th>
                </tr>
              </thead>
              <tbody>
                {report.changes.map((x) => (
                  <tr key={x.scenario_id}>
                    <td>
                      <a href={"#run/" + right.id + "/id/" + x.scenario_id}>
                        {x.scenario_id} ↗
                      </a>
                    </td>
                    <td>{x.baseline || "—"}</td>
                    <td>{x.candidate || "—"}</td>
                    <td>{x.expected}</td>
                    <td>
                      {x.unresolved
                        ? "Unresolved"
                        : x.new_critical
                          ? "New critical"
                          : x.expected === x.candidate
                            ? "Gained"
                            : x.expected === x.baseline
                              ? "Lost"
                              : "Changed"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </Section>
  );
}
