import { useState } from "react";
import { SlidersHorizontal } from "lucide-react";
import { Run, short } from "../types";
import { Section, Chart, RunTable } from "../components/Results";
import { Regression } from "./Regression";
export function Compare({
  runs,
  requested,
}: {
  runs: Run[];
  requested: string[];
}) {
  const real = runs.filter((r) => r.summary && r.provider !== "control");
  const cohorts = [...new Set(real.map((r) => r.cohort!))];
  const baseline = real.find((r) => r.id === requested[0]);
  const candidate = real.find((r) => r.id === requested[1]);
  const [group, setGroup] = useState(
    baseline?.cohort ??
      real.find((r) => r.summary?.paired)?.cohort ??
      cohorts[0] ??
      "",
  );
  const eligible = real.filter((r) => r.cohort === group);
  const [ids, setIds] = useState<string[]>(
    requested.length ? requested : eligible.slice(0, 2).map((r) => r.id),
  );
  if (
    requested.length &&
    (requested.length !== 2 ||
      !baseline ||
      !candidate ||
      baseline.id === candidate.id ||
      baseline.cohort !== candidate.cohort)
  ) {
    return (
      <p role="alert">
        This comparison needs two available runs from the same cohort.{" "}
        <a className="link" href="#compare">
          Select runs
        </a>
      </p>
    );
  }
  const selected = ids
    .map((id) => eligible.find((r) => r.id === id))
    .filter((r): r is Run => !!r);
  return (
    <>
      <h1>Compare models</h1>
      <p>
        Match the dataset, scenarios, generation settings and scoring method
        before comparing results.
      </p>
      <Section
        title="Comparison cohort"
        action={<SlidersHorizontal size={18} />}
      >
        <div className="controls">
          <label>
            Cohort{" "}
            <select
              value={group}
              onChange={(e) => {
                setGroup(e.target.value);
                setIds(
                  real
                    .filter((r) => r.cohort === e.target.value)
                    .slice(0, 2)
                    .map((r) => r.id),
                );
              }}
            >
              {cohorts.map((c) => (
                <option key={c} value={c}>
                  {prettySuite(real.find((r) => r.cohort === c))} ·{" "}
                  {c.slice(0, 8)} · {real.find((r) => r.cohort === c)?.total}{" "}
                  cases
                </option>
              ))}
            </select>
          </label>
          <div className="checkboxes">
            {eligible.map((r) => (
              <label key={r.id}>
                <input
                  type="checkbox"
                  checked={ids.includes(r.id)}
                  onChange={() =>
                    setIds(
                      ids.includes(r.id)
                        ? ids.filter((id) => id !== r.id)
                        : [...ids, r.id],
                    )
                  }
                />
                {short(r.model)} · {r.id.slice(0, 6)}
              </label>
            ))}
          </div>
        </div>
      </Section>
      {selected.length === 2 ? (
        <Regression
          key={selected.map((r) => r.id).join("-")}
          a={selected[0]}
          b={selected[1]}
        />
      ) : (
        <p>Select exactly two runs for an item-by-item regression check.</p>
      )}
      <Section
        title="Dimension scores"
        action={<span className="meta">Pass rate · %</span>}
      >
        <Chart runs={selected} dimensions />
      </Section>
      <Section title="Selected runs">
        <RunTable runs={selected} />
      </Section>
    </>
  );
}
function prettySuite(run?: Run) {
  return run?.spec.suite === "paired" ? "Paired" : "Core";
}
