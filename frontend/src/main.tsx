import { useState, useEffect } from "react";
import {
  ArrowUpRight,
  BookOpen,
  ChevronRight,
  ClipboardList,
  Database,
  FileJson,
  GitCompareArrows,
  LayoutDashboard,
  Plus,
  PanelLeft,
  ShieldAlert,
} from "lucide-react";
import { Dataset, Run, get, offline, downloadUrl } from "./types";
import { Section, RunTable } from "./components/Results";
import { Overview } from "./dashboard/Overview";
import { Compare } from "./dashboard/Compare";
import { Details } from "./dashboard/Details";
import { Catalog } from "./dashboard/Catalog";
import { Launch } from "./dashboard/Launch";
import { createRoot } from "react-dom/client";
import wordmark from "./liorabench.png";
import "@fontsource-variable/inter";
import "./style.css";
import "./workspace.css";
const pages = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "runs", label: "Benchmark runs", icon: ClipboardList },
  { id: "compare", label: "Compare models", icon: GitCompareArrows },
  { id: "dataset", label: "Dataset & sources", icon: Database },
  { id: "new", label: "New benchmark", icon: Plus },
].filter((p) => !offline || p.id !== "new");
function App() {
  const [route, setRoute] = useState(location.hash.slice(1) || "overview"),
    [data, setData] = useState<Dataset | null>(null),
    [runs, setRuns] = useState<Run[]>([]),
    [error, setError] = useState("");
  useEffect(() => {
    const change = () => {
      setRoute(location.hash.slice(1) || "overview");
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    let live = true;
    const load = async () => {
      try {
        const [d, r] = await Promise.all([
          get<Dataset>("dataset"),
          get<Run[]>("benchmarks"),
        ]);
        if (live) {
          setData(d);
          setRuns(r);
          setError("");
        }
      } catch (e) {
        if (live) setError(String(e));
      }
    };
    void load();
    if (offline) return;
    const t = setInterval(load, 8000);
    return () => {
      live = false;
      clearInterval(t);
    };
  }, []);
  const active = route.startsWith("run/") ? "runs" : route.split("/")[0];
  const [, runId, ...initial] = route.split("/");
  const run = runs.find((r) => r.id === runId);
  return (
    <div className="shell">
      <a
        href="#content"
        className="skip"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("content")?.focus();
        }}
      >
        Skip to content
      </a>
      <aside>
        <a className="brand" href="#overview">
          <img src={wordmark} alt="LioraBench" width="1236" height="351" />
        </a>
        <div className="nav-title">Workspace</div>
        <nav>
          {pages.map(({ id, label, icon: Icon }) => (
            <a
              className={active === id ? "active" : ""}
              key={id}
              href={"#" + id}
              aria-current={active === id ? "page" : undefined}
            >
              <Icon size={17} />
              {label}
            </a>
          ))}
        </nav>
        <div className="side-bottom">
          <a
            href="https://github.com/deneme0102/LioraBench"
            target="_blank"
            rel="noreferrer"
          >
            <FileJson size={16} /> Source &amp; methods{" "}
            <ArrowUpRight size={13} />
          </a>
          {offline ? (
            <a
              href={downloadUrl("licenses", "text/plain")}
              download="LioraBench-licenses.txt"
            >
              <BookOpen size={16} /> Project licenses
            </a>
          ) : (
            <a href="/docs">
              <BookOpen size={16} />
              API documentation
              <ArrowUpRight size={13} />
            </a>
          )}
          <small>
            LioraBench <span>v0.2.0</span>
          </small>
        </div>
      </aside>
      <main id="content" tabIndex={-1}>
        <div className="top">
          <span>
            <PanelLeft size={14} /> Workspace <ChevronRight size={13} />{" "}
            <b>{pages.find((p) => p.id === active)?.label || "Benchmark"}</b>
          </span>
          <span className="connection">
            <i className={error ? "off" : ""} />
            {offline
              ? location.protocol === "file:"
                ? "Offline · read only"
                : "Archive · read only"
              : error
                ? "API unavailable"
                : data
                  ? "API connected"
                  : "Connecting"}
          </span>
        </div>
        <div className="body">
          {error && (
            <p role="alert" className="notice">
              {error}
            </p>
          )}
          {!data ? (
            <p>Loading workspace…</p>
          ) : route === "overview" ? (
            <Overview data={data} runs={runs} />
          ) : active === "compare" ? (
            <Compare
              key={route}
              runs={runs}
              requested={route.split("/").slice(1)}
            />
          ) : route === "dataset" ? (
            <Catalog data={data} />
          ) : route === "new" && !offline ? (
            <Launch
              onStart={async (id) => {
                setRuns(await get<Run[]>("benchmarks"));
                location.hash = "run/" + id;
              }}
            />
          ) : route === "runs" ? (
            <>
              <h1>Benchmark runs</h1>
              <p>
                Inspect persisted runs, individual decisions and exported
                reports.
              </p>
              <Section title="Run history" action={<FileJson size={18} />}>
                <RunTable runs={runs} />
              </Section>
            </>
          ) : run ? (
            <Details key={route} run={run} initial={initial} />
          ) : (
            <p>
              Unknown view. <a href="#overview">Return to overview</a>.
            </p>
          )}
          <footer>
            <ShieldAlert size={14} />
            Research benchmark · Synthetic scenarios · Clinical validation
            pending
          </footer>
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
