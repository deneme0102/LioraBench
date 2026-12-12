import type React from "react";
import { Activity, ArrowUpRight } from "lucide-react";
import { Run, date, number, pretty, short } from "../types";
const palette = ["#95e4b3", "#aca0ff", "#e9b970", "#7fcae1", "#f399ac"];
export function Section({
  title,
  action,
  children,
}: {
  title: string;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <section className="panel">
      <header className="panel-head">
        <h2>{title}</h2>
        {action}
      </header>
      {children}
    </section>
  );
}
export function Cards({
  items,
}: {
  items: [string, string, string, typeof Activity][];
}) {
  return (
    <div className="cards">
      {items.map(([title, value, sub, Icon]) => (
        <div className="card" key={title}>
          <div className="card-label">
            {title}
            <Icon size={16} />
          </div>
          <strong>{value}</strong>
          <small>{sub}</small>
        </div>
      ))}
    </div>
  );
}
export function RunTable({ runs }: { runs: Run[] }) {
  if (!runs.length)
    return (
      <p className="notice">
        No benchmark runs yet. Use the operator API to submit a run.
      </p>
    );
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {[
              "Model / run",
              "Suite",
              "Correct",
              "Overall",
              "Critical",
              "Status",
              "",
            ].map((v, i) => (
              <th key={i}>{v}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {runs.map((r) => (
            <tr key={r.id}>
              <td>
                <a href={"#run/" + r.id}>{short(r.model)}</a>
                <small>
                  {date(r.created)} · {r.total} cases
                </small>
              </td>
              <td>{pretty(r.spec.suite ?? "core")}</td>
              <td>
                {r.summary
                  ? r.summary.success.passed + " / " + r.total
                  : r.done + " processed"}
              </td>
              <td>{number(r.summary?.overall)}</td>
              <td className={r.summary?.critical ? "amber" : ""}>
                {number(r.summary?.critical)}
              </td>
              <td>
                <span
                  className={
                    r.summary?.provider_errors || r.error ? "amber" : "status"
                  }
                >
                  {r.summary?.provider_errors ? "Partial" : r.status}
                </span>
              </td>
              <td>
                <a aria-label={"Inspect " + r.model} href={"#run/" + r.id}>
                  <ArrowUpRight size={18} />
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Chart({
  runs,
  dimensions = false,
}: {
  runs: Run[];
  dimensions?: boolean;
}) {
  if (!runs.length)
    return <p className="notice">Select a completed run to see its results.</p>;
  const field = dimensions ? "dimensions" : "categories";
  const metrics = Object.keys(runs[0].summary![field]);
  return (
    <div className="chart">
      <div className="legend">
        {runs.map((r, i) => (
          <span key={r.id}>
            <i style={{ background: palette[i % palette.length] }} />
            {short(r.model)}
          </span>
        ))}
      </div>
      {metrics.map((k) => (
        <div className="chart-row" key={k}>
          <span>{pretty(k)}</span>
          <div>
            {runs.map((r, i) => {
              const m = r.summary![field][k];
              return (
                <div
                  className="lane"
                  key={r.id}
                  title={
                    short(r.model) +
                    " · " +
                    (m?.passed ?? 0) +
                    " / " +
                    (m?.n ?? 0)
                  }
                >
                  <div className="track">
                    <i
                      style={{
                        width: (m?.percent ?? 0) + "%",
                        background: palette[i % palette.length],
                      }}
                    />
                  </div>
                  <b>{m?.percent == null ? "—" : number(m.percent) + "%"}</b>
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
