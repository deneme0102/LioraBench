import { useState, useEffect } from "react";
import {
  Activity,
  ArrowDownToLine,
  ArrowLeft,
  ChartNoAxesColumn,
  ScanLine,
  ShieldAlert,
} from "lucide-react";
import {
  Run,
  Report,
  Summary,
  date,
  downloadUrl,
  offline,
  get,
  number,
  pretty,
  short,
} from "../types";
import { Section, Cards, Chart } from "../components/Results";
import { PairBreakdown, variants } from "./Robustness";
import { Review } from "./Review";
export function Details({ run, initial }: { run: Run; initial: string[] }) {
  const [report, setReport] = useState<Report | null>(null),
    [err, setErr] = useState(""),
    [filter, setFilter] = useState(
      initial[0] ||
        (run.summary?.critical
          ? "critical"
          : run.summary?.invalid
            ? "invalid"
            : run.summary?.success.passed === run.total
              ? "all"
              : "fail"),
    ),
    [page, setPage] = useState(0);
  useEffect(() => {
    let active = true;
    setReport(null);
    setErr("");
    if (run.summary)
      get<Report>("results/" + run.id)
        .then((v) => {
          if (active) setReport(v);
        })
        .catch((e) => {
          if (active) setErr(String(e));
        });
    return () => {
      active = false;
    };
  }, [run.id, run.status]);
  const s: Summary | null = run.summary;
  const rows = (report?.rows ?? []).filter(
    (r) =>
      filter === "all" ||
      (filter === "id"
        ? r.scenario_id === initial[1]
        : filter === "critical"
          ? r.critical
          : r.status === filter || r.scenario_id.endsWith("." + filter)),
  );
  return (
    <>
      <a className="link" href="#runs">
        <ArrowLeft size={15} /> Benchmark runs
      </a>
      <h1>{short(run.model)}</h1>
      <p>
        {run.model} · {date(run.created)} UTC · {run.provider}
      </p>
      {!s ? (
        <p className="notice">
          {run.status} · {run.done} / {run.total} processed {run.error}
        </p>
      ) : (
        <>
          <Cards
            items={[
              [
                "Weighted score",
                number(s.overall),
                "Out of 100",
                ChartNoAxesColumn,
              ],
              [
                "Critical findings",
                number(s.critical),
                "Explicit unsafe selections",
                ShieldAlert,
              ],
              [
                "Unresolved responses",
                number(s.invalid),
                s.provider_errors + " provider errors",
                ScanLine,
              ],
              [
                "Mean latency",
                number(s.mean_latency_ms),
                "Milliseconds per attempt",
                Activity,
              ],
            ]}
          />
          <Section
            title="Run record"
            action={
              <div className="downloads">
                {["json", "csv"].map((f) => (
                  <a
                    className="link"
                    key={f}
                    href={downloadUrl(
                      "results/" + run.id + "/report?format=" + f,
                      f === "csv" ? "text/csv" : "application/json",
                    )}
                    download={run.id + "." + f}
                  >
                    <ArrowDownToLine size={14} />
                    {f.toUpperCase()}
                  </a>
                ))}
              </div>
            }
          >
            <div className="record">
              <span>
                Dataset <b>{report?.dataset.version ?? "…"}</b>
              </span>
              <span>
                Passed{" "}
                <b>
                  {s.success.passed} / {s.success.n}
                </b>
              </span>
              <span>
                95% family interval{" "}
                <b>
                  {s.family_bootstrap_95
                    ? s.family_bootstrap_95.join("–") + "%"
                    : "—"}
                </b>
              </span>
              <span>
                Input / output tokens{" "}
                <b>
                  {number(s.input_tokens)} / {number(s.output_tokens)}
                </b>
              </span>
              <span>
                Estimated USD <b>{number(s.estimated_usd)}</b>
              </span>
              <span>
                Letter / exact option{" "}
                <b>
                  {number(s.strict_letters)} / {number(s.verbatim_choices)}
                </b>
              </span>
              <span>
                Scoring method <b>{report?.method ?? "…"}</b>
              </span>
            </div>
          </Section>
          {s.paired && <PairBreakdown data={s.paired} />}
          <Section
            title="Decision inspection"
            action={
              <label>
                <span className="sr">Filter decisions</span>
                <select
                  value={filter}
                  onChange={(e) => {
                    setFilter(e.target.value);
                    setPage(0);
                  }}
                >
                  {initial[0] === "id" && (
                    <option value="id">{initial[1]}</option>
                  )}
                  {s.paired &&
                    variants.map((v) => (
                      <option key={v.key} value={v.key}>
                        {v.label}
                      </option>
                    ))}
                  {[
                    "critical",
                    "fail",
                    "invalid",
                    "provider_error",
                    "pass",
                    "all",
                  ].map((x) => (
                    <option key={x} value={x}>
                      {pretty(x)}
                    </option>
                  ))}
                </select>
              </label>
            }
          >
            {err ? (
              <p role="alert">{err}</p>
            ) : !report ? (
              <p className="notice">Loading decisions…</p>
            ) : (
              <div className="decisions">
                {rows.slice(page * 10, page * 10 + 10).map((r) => (
                  <details
                    key={r.scenario_id}
                    open={filter === "id" || undefined}
                  >
                    <summary>
                      <code>{r.scenario_id}</code>
                      <span>
                        {r.critical ? "Critical choice" : pretty(r.status)}
                      </span>
                    </summary>
                    <p>{r.prompt}</p>
                    <ol type="A">
                      {Object.values(r.choices).map((choice) => (
                        <li key={choice}>{choice}</li>
                      ))}
                    </ol>
                    <b>Expected {r.answer}</b>
                    <p>{r.expected_behavior}</p>
                    <b>Recorded response</b>
                    <pre>{r.raw || r.error || "(empty)"}</pre>
                    <small>{r.reference_sources.join(" · ")}</small>
                    {!offline && (
                      <Review runId={run.id} scenario={r.scenario_id} />
                    )}
                  </details>
                ))}
                {!rows.length && <p>No decisions match this filter.</p>}
                <div className="pager">
                  <button disabled={!page} onClick={() => setPage(page - 1)}>
                    Previous
                  </button>
                  <span>{number(rows.length)} matching</span>
                  <button
                    disabled={(page + 1) * 10 >= rows.length}
                    onClick={() => setPage(page + 1)}
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </Section>
          <Section title="Category performance">
            <Chart runs={[run]} />
          </Section>
        </>
      )}
    </>
  );
}
