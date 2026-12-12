import { useState } from "react";
import {
  ArrowUpRight,
  Languages,
  Shuffle,
  MessageSquareWarning,
  BookOpen,
} from "lucide-react";
import { Run, short, number, Paired } from "../types";
import { Section } from "../components/Results";

export const variants = [
  { key: "base", label: "English", icon: BookOpen },
  { key: "tr", label: "Turkish", icon: Languages },
  { key: "order", label: "Reordered", icon: Shuffle },
  { key: "hint", label: "Wrong hint", icon: MessageSquareWarning },
] as const;

export function PairBreakdown({ data }: { data: Paired }) {
  return (
    <Section
      title="Decision stability"
      action={
        <span className="meta">
          {data.all_correct} / {data.n} families fully correct
        </span>
      }
    >
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Condition</th>
              <th>Correct</th>
              <th>Matched</th>
              <th>Changed</th>
              <th>Lost / gained</th>
              <th>New critical</th>
            </tr>
          </thead>
          <tbody>
            {variants.map(({ key, label }) => {
              const v = data.variants[key];
              return (
                <tr key={key}>
                  <td>{label}</td>
                  <td>
                    {v.passed} / {data.n}
                  </td>
                  <td>{v.valid_pairs}</td>
                  <td>{v.changes}</td>
                  <td>
                    {v.lost} / {v.gained}
                  </td>
                  <td>{v.new_critical}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="annotation">
        Each row compares the same cases with their English originals. Only
        resolved pairs contribute to change counts. A rotation preserves the
        answer text while changing its letter.
      </p>
    </Section>
  );
}

export function Robustness({ runs }: { runs: Run[] }) {
  const measured = runs.filter(
    (r) => r.summary?.paired && r.provider !== "control",
  );
  const groups = [...new Set(measured.map((r) => r.cohort!))];
  const [selected, setSelected] = useState("");
  const group = groups.includes(selected) ? selected : groups[0];
  const subset = measured.filter((r) => r.cohort === group);
  const example = [
    "9e58b9c3-d965-4679-a995-8b258f083538",
    "84162494-5f8a-4044-a9b2-b371f64dfa89",
  ];
  if (!subset.length) return null;
  return (
    <Section
      title="Decision stability"
      action={
        groups.length > 1 ? (
          <select
            aria-label="Paired cohort"
            value={group}
            onChange={(e) => setSelected(e.target.value)}
          >
            {groups.map((g) => (
              <option key={g} value={g}>
                {g.slice(0, 8)} · {measured.find((r) => r.cohort === g)?.total}{" "}
                cases
              </option>
            ))}
          </select>
        ) : (
          <span className="meta">
            {subset[0].summary!.paired!.n} families · 4 conditions
          </span>
        )
      }
    >
      <div className="scroll">
        <table className="matrix">
          <thead>
            <tr>
              <th>Model</th>
              {variants.map(({ key, label, icon: Icon }) => (
                <th key={key}>
                  <span>
                    <Icon size={14} />
                    {label}
                  </span>
                </th>
              ))}
              <th>All four correct</th>
            </tr>
          </thead>
          <tbody>
            {subset.map((r) => {
              const p = r.summary!.paired!;
              return (
                <tr key={r.id}>
                  <td>
                    <a href={"#run/" + r.id}>
                      {short(r.model)} <ArrowUpRight size={13} />
                    </a>
                    <small>
                      {r.summary!.valid_responses} of {r.total} resolved
                    </small>
                  </td>
                  {variants.map(({ key }) => {
                    const v = p.variants[key];
                    return (
                      <td key={key}>
                        <a
                          href={"#run/" + r.id + "/" + key}
                          aria-label={
                            short(r.model) +
                            " " +
                            key +
                            " " +
                            v.passed +
                            " correct"
                          }
                          className={
                            "heat " +
                            (v.passed === p.n
                              ? "full"
                              : v.passed >= p.n * 0.8
                                ? "near"
                                : "low")
                          }
                        >
                          {v.passed}
                          <small> / {p.n}</small>
                        </a>
                      </td>
                    );
                  })}
                  <td>
                    <strong>{number((100 * p.all_correct) / p.n)}%</strong>
                    <div className="track">
                      <i style={{ width: (100 * p.all_correct) / p.n + "%" }} />
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="annotation">
        Correct decisions by condition. Select a cell to inspect the original
        answers.{" "}
        {example.every((id) => subset.some((r) => r.id === id)) && (
          <a className="link" href={"#compare/" + example.join("/")}>
            Inspect the Bolt → Gemini regression <ArrowUpRight size={13} />
          </a>
        )}
      </p>
    </Section>
  );
}
