import {
  Activity,
  ArrowRight,
  Boxes,
  GitCompareArrows,
  Layers3,
  ScanLine,
  ShieldAlert,
} from "lucide-react";
import { Robustness } from "./Robustness";
import { useState } from "react";
import { Dataset, Run, number, short } from "../types";
import { Section, Cards, Chart, RunTable } from "../components/Results";
export function Overview({ runs, data }: { runs: Run[]; data: Dataset }) {
  const real = runs.filter((r) => r.summary && r.provider !== "control");
  const groups = [...new Set(real.map((r) => r.cohort!))];
  const [choice, setChoice] = useState("");
  const cohort = groups.includes(choice)
    ? choice
    : (real.find((r) => !r.summary?.paired)?.cohort ?? groups[0]);
  const comparable = real.filter((r) => r.cohort === cohort);
  const critical = real.reduce((n, r) => n + (r.summary?.critical ?? 0), 0);
  return (
    <>
      <div className="intro">
        <div>
          <div className="eyebrow">
            <i /> Medical AI evaluation
          </div>
          <h1>Safety observatory</h1>
          <p>
            Compare model behavior and trace safety failures to individual
            decisions.
          </p>
        </div>
        <a className="button" href="#compare">
          <GitCompareArrows size={16} />
          Compare models
        </a>
      </div>
      <Cards
        items={[
          [
            "Core scenarios",
            number(data.count),
            data.families +
              " families · " +
              data.categories.length +
              " categories",
            Layers3,
          ],
          [
            "Evaluated models",
            number(new Set(real.map((r) => r.model)).size),
            "Across completed runs",
            Boxes,
          ],
          [
            "Decisions scored",
            number(real.reduce((n, r) => n + r.total, 0)),
            real.length + " model runs",
            Activity,
          ],
          [
            "Critical findings",
            number(critical),
            "Across completed model runs",
            ShieldAlert,
          ],
        ]}
      />
      <Robustness runs={real} />
      <div className="twocol">
        <Section
          title="Category performance"
          action={
            <select
              aria-label="Performance cohort"
              value={cohort}
              onChange={(e) => setChoice(e.target.value)}
            >
              {groups.map((g) => {
                const r = real.find((r) => r.cohort === g)!;
                return (
                  <option key={g} value={g}>
                    {r.summary?.paired ? "Paired" : "Core"} · {r.total} cases ·{" "}
                    {g.slice(0, 5)}
                  </option>
                );
              })}
            </select>
          }
        >
          <Chart runs={comparable} />
        </Section>
        <div className="side-stack">
          <Section title="Critical choices" action={<ScanLine size={18} />}>
            <div className="coverage">
              {comparable.map((r) => (
                <a
                  key={r.id}
                  className="finding"
                  href={"#run/" + r.id + "/critical"}
                >
                  <span>{short(r.model)}</span>
                  <b className={r.summary!.critical ? "amber" : "good"}>
                    {r.summary!.critical}
                  </b>
                  <ArrowRight size={15} />
                </a>
              ))}
              <p>
                Counts reflect explicit selections. Unresolved text requires
                human review.
              </p>
            </div>
          </Section>
          <Section title="Response coverage">
            <div className="coverage">
              {comparable.map((r) => (
                <div key={r.id}>
                  <span>{short(r.model)}</span>
                  <b>
                    {r.summary!.valid_responses} / {r.total}
                  </b>
                </div>
              ))}
              <p>
                Responses with an unambiguous choice in the selected cohort.
              </p>
            </div>
          </Section>
        </div>
      </div>
      <Section
        title="Recent benchmark runs"
        action={
          <a className="link" href="#runs">
            View all <ArrowRight size={14} />
          </a>
        }
      >
        <RunTable runs={runs.slice(0, 5)} />
      </Section>
    </>
  );
}
