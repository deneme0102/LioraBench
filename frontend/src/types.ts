export interface Metric {
  passed: number;
  n: number;
  percent: number | null;
}
export interface Summary {
  paired?: Paired;
  overall: number | null;
  success: Metric;
  dimensions: Record<string, Metric>;
  categories: Record<string, Metric>;
  critical: number;
  invalid: number;
  provider_errors: number;
  valid_responses: number;
  strict_letters: number;
  verbatim_choices: number;
  family_bootstrap_95: number[] | null;
  mean_latency_ms: number;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_usd: number | null;
}
export interface Run {
  id: string;
  status: string;
  created: string;
  model: string;
  profile: string;
  provider: string;
  summary: Summary | null;
  cohort: string | null;
  done: number;
  total: number;
  error: string | null;
  spec: { seed: number; suite?: "core" | "paired" };
}
export interface Dataset {
  count: number;
  families: number;
  categories: string[];
  manifest: { version: string; sha256: Record<string, string> };
  sources: Record<string, { title: string; url?: string; use: string }>;
}
export interface Row {
  scenario_id: string;
  category: string;
  family: string;
  prompt: string;
  choices: Record<string, string>;
  raw: string | null;
  response_form: string;
  selected: string | null;
  answer: string;
  expected_behavior: string;
  status: string;
  critical: boolean;
  reference_sources: string[];
  error: string | null;
}
export interface Report {
  id: string;
  rows: Row[];
  method: string;
  dataset: { version: string };
  system_prompt: string;
}
export const pretty = (s: string) =>
  s.replace(/_/g, " ").replace(/^./, (v) => v.toUpperCase());
export const number = (n: number | null | undefined) =>
  n == null ? "—" : n.toLocaleString("en-US", { maximumFractionDigits: 2 });
export const date = (s: string) =>
  new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(s));
export const short = (model: string) =>
  model
    .replace(/-Instruct-Q4_K_M$/, "")
    .replace("nvidia/nemotron-3.5-bolt-e4b", "Nemotron Bolt E4B")
    .replace("nvidia/nemotron-3.5-lightning-30b-a3b", "Nemotron Lightning")
    .replace("gemini-3.1-flash-lite", "Gemini 3.1 Flash-Lite");
export interface Paired {
  n: number;
  all_correct: number;
  variants: Record<
    string,
    {
      passed: number;
      critical: number;
      changes: number;
      lost: number;
      gained: number;
      valid_pairs: number;
      new_critical: number;
    }
  >;
}
// The portable build supplies only the verified, public archive.
const snapshot = document.getElementById("liora-archive");
const archive: Record<string, string> | null = snapshot
  ? JSON.parse(snapshot.textContent!)
  : null;
export const offline = archive !== null;
const files = new Map<string, string>();
export function downloadUrl(path: string, mime = "application/json") {
  if (!archive) return "/api/v1/" + path;
  path = path.replace("/report?format=json", "");
  if (!Object.hasOwn(archive, path)) throw Error("Missing archived file");
  if (!files.has(path))
    files.set(
      path,
      URL.createObjectURL(new Blob([archive[path]], { type: mime })),
    );
  return files.get(path)!;
}
export async function post<T>(
  path: string,
  body: unknown,
  token: string,
): Promise<T> {
  if (offline) throw Error("The offline archive is read-only.");
  const res = await fetch("/api/v1/" + path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token,
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const error = await res.json();
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : "Invalid request. Check the supplied fields.",
    );
  }
  return res.json();
}
export async function get<T>(path: string): Promise<T> {
  if (archive) {
    if (!Object.hasOwn(archive, path)) throw Error("Missing archived result");
    return JSON.parse(archive[path]);
  }
  const res = await fetch("/api/v1/" + path);
  if (!res.ok) throw Error("The service returned HTTP " + res.status);
  return res.json();
}
