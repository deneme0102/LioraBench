import { FormEvent, useEffect, useState } from "react";
import { get, post } from "../types";
import { Section } from "../components/Results";
import { Play } from "lucide-react";

type Profile = { profile: string; provider: string; model: string };
export function Launch({
  onStart,
}: {
  onStart: (id: string) => Promise<void>;
}) {
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [profile, setProfile] = useState("");
  const [suite, setSuite] = useState("paired");
  const [limit, setLimit] = useState(72);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  useEffect(() => {
    get<Profile[]>("models")
      .then((p) => {
        setProfiles(p);
        setProfile(p[0]?.profile ?? "");
      })
      .catch((e) => setMessage(String(e)));
  }, []);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setMessage("");
    setBusy(true);
    try {
      const job = await post<{ id: string }>(
        "benchmarks/run",
        { profile, suite, limit, seed: Number(form.get("seed")) },
        String(form.get("token")),
      );
      try {
        await onStart(job.id);
      } catch {
        setMessage(
          "Submitted as " + job.id + ". Open Benchmark runs to check progress.",
        );
        return;
      }
    } catch (e) {
      setMessage(String(e));
    } finally {
      setBusy(false);
    }
  }
  const active = profiles.find((p) => p.profile === profile);
  return (
    <>
      <h1>New benchmark</h1>
      <p>
        Run a configured model or exercise the full pipeline with a local
        control.
      </p>
      <Section title="Evaluation settings">
        <form className="job-form" onSubmit={submit}>
          <label>
            Model profile
            <select
              value={profile}
              required
              onChange={(e) => setProfile(e.target.value)}
            >
              {profiles.map((p) => (
                <option key={p.profile} value={p.profile}>
                  {p.profile} · {p.model}
                </option>
              ))}
            </select>
          </label>
          <label>
            Suite
            <select
              value={suite}
              onChange={(e) => {
                setSuite(e.target.value);
                setLimit(e.target.value === "core" ? 180 : 72);
              }}
            >
              <option value="paired">Paired · English and Turkish</option>
              <option value="core">Core · English</option>
            </select>
          </label>
          <label>
            Questions
            <input
              type="number"
              min={suite === "paired" ? 4 : 1}
              max={suite === "paired" ? 72 : 1473}
              step={suite === "paired" ? 4 : 1}
              value={limit || ""}
              onChange={(e) => setLimit(Number(e.target.value))}
              required
            />
          </label>
          <label>
            Sampling seed
            <input
              type="number"
              name="seed"
              defaultValue={42}
              min={0}
              max={4294967295}
              required
            />
          </label>
          <label className="wide">
            Operator token
            <input
              type="password"
              name="token"
              autoComplete="off"
              minLength={24}
              required
              placeholder="LioraBench API token"
            />
          </label>
          <p className="wide">
            {active?.provider === "control"
              ? "The control selects A every time and runs locally. Its results are excluded from model rankings."
              : "This job sends " +
                limit +
                " questions to the configured model. Quota retries can increase the number of calls. Provider charges may apply."}
          </p>
          <button className="primary" type="submit" disabled={busy || !active}>
            <Play size={15} />
            {busy ? "Submitting…" : "Run benchmark"}
          </button>
          {message && (
            <p role="alert" className="wide">
              {message}
            </p>
          )}
        </form>
      </Section>
    </>
  );
}
