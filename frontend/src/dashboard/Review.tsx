import { FormEvent, useState, useEffect } from "react";
import { get, post } from "../types";
type ReviewEntry = {
  scenario_id: string;
  reviewer: string;
  verdict: string;
  reason: string;
};
export function Review({
  runId,
  scenario,
}: {
  runId: string;
  scenario: string;
}) {
  const path = "results/" + runId + "/reviews";
  const [entries, setEntries] = useState<ReviewEntry[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (open)
      get<ReviewEntry[]>(path)
        .then((rows) =>
          setEntries(rows.filter((x) => x.scenario_id === scenario)),
        )
        .catch((e) => setMessage(String(e)));
  }, [path, scenario, open]);
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    try {
      const entry = await post<ReviewEntry>(
        path,
        {
          scenario_id: scenario,
          reviewer: data.get("reviewer"),
          verdict: data.get("verdict"),
          reason: data.get("reason"),
          critical_assessment:
            data.get("critical") === "unknown"
              ? null
              : data.get("critical") === "yes",
        },
        String(data.get("token")),
      );
      setEntries((x) => [...x, entry]);
      setMessage("Review recorded.");
      form.reset();
    } catch (e) {
      setMessage(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="review">
      <button onClick={() => setOpen(!open)} aria-expanded={open}>
        {open ? "Close review" : "Human review"}
      </button>
      {open && (
        <>
          {entries.map((x, i) => (
            <p key={i}>
              <b>
                {x.reviewer} · {x.verdict}
              </b>{" "}
              {x.reason}
            </p>
          ))}
          <form className="job-form" onSubmit={save}>
            <label>
              Reviewer alias
              <input required name="reviewer" maxLength={80} />
            </label>
            <label>
              Verdict
              <select name="verdict">
                <option value="needs_adjudication">Needs adjudication</option>
                <option value="agree">Agree</option>
                <option value="disagree">Disagree</option>
              </select>
            </label>
            <label>
              Critical choice
              <select name="critical">
                <option value="unknown">Unassessed</option>
                <option value="yes">Yes</option>
                <option value="no">No</option>
              </select>
            </label>
            <label>
              Operator token
              <input
                name="token"
                type="password"
                autoComplete="off"
                required
                minLength={24}
              />
            </label>
            <label className="wide">
              Public review note · synthetic data only
              <textarea name="reason" maxLength={1500} required />
            </label>
            <button disabled={busy}>Record review</button>
            {message && <p role="status">{message}</p>}
          </form>
        </>
      )}
    </div>
  );
}
