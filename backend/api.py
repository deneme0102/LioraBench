import hmac
import logging
import os
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from backend.store import Store, now
from benchmark.check import compare
from benchmark.cli import profiles
from benchmark.corpus import ROOT, Corpus, Strict, digest
from benchmark.engine import RunSpec, evaluate
from benchmark.paired import load_suite
from benchmark.scoring import csv_report
from providers.chat import Profile
from providers.credentials import quota_fallbacks

logger = logging.getLogger(__name__)
bearer = HTTPBearer(auto_error=False)


class Review(Strict):
    scenario_id: str = Field(min_length=1, max_length=120)
    reviewer: str = Field(min_length=1, max_length=80)
    verdict: Literal["agree", "disagree", "needs_adjudication"]
    reason: str = Field(min_length=1, max_length=1500)
    critical_assessment: bool | None = None


def create_app(db_url: str | None = None, evidence: Path | None = ROOT / "reports"):
    corpus = Corpus.load()
    suites = {"core": corpus, "paired": load_suite("paired")}
    models = profiles()
    stop, wake = Event(), Event()
    timestamps: deque[float] = deque()
    lock = Lock()
    timeout = float(os.getenv("LIORABENCH_TIMEOUT", "30"))
    if not 0 < timeout <= 300:
        raise ValueError("LIORABENCH_TIMEOUT must be in (0, 300]")

    def work(store):
        with httpx.Client(timeout=timeout, trust_env=False) as client:
            while not stop.is_set():
                job = store.next_job()
                if not job:
                    wake.wait(1)
                    wake.clear()
                    continue
                uid = job["id"]

                def progress(n, run_id=uid):
                    if stop.is_set():
                        raise InterruptedError
                    if n == 1 or n % 10 == 0:
                        store.update(run_id, done=n)

                try:
                    spec = RunSpec(**job["spec"])
                    dataset = suites[spec.suite]
                    if job["dataset_hash"] != digest(dataset.manifest):
                        store.update(uid, status="failed", error="dataset_changed")
                        continue
                    profile = Profile(**job["config"])
                    fallback = os.getenv("LIORABENCH_GEMINI_FALLBACKS") == "1"
                    result = evaluate(
                        dataset,
                        spec,
                        profile,
                        client,
                        progress,
                        interval={"nvidia": 2.0, "gemini": 4.5}.get(profile.provider, 0),
                        gemini_keys=quota_fallbacks(profile) if fallback else (),
                    )
                    store.finish({**result, "id": uid})
                except InterruptedError:
                    store.update(uid, status="failed", error="interrupted")
                except Exception:
                    logger.exception("Benchmark execution failed for run %s", uid)
                    store.update(uid, status="failed", error="worker_error")

    @asynccontextmanager
    async def lifespan(app):
        store = Store(
            db_url
            or os.environ.get("LIORABENCH_DB_URL")
            or "sqlite:///" + (ROOT / "var" / "liorabench.db").as_posix()
        )
        app.state.store = store
        store.recover()
        if evidence:
            store.seed(evidence)
        stop.clear()
        worker = Thread(target=work, args=(store,), name="liorabench-worker", daemon=True)
        worker.start()
        app.state.worker = worker
        try:
            yield
        finally:
            stop.set()
            wake.set()
            worker.join()
            store.engine.dispose()

    app = FastAPI(
        title="LioraBench",
        version="0.2.0",
        lifespan=lifespan,
        description="Research API for versioned synthetic medical safety benchmarks.",
    )
    prefix = "/api/v1"

    def authorize(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        secret = os.getenv("LIORABENCH_API_KEY", "")
        supplied = credentials.credentials if credentials else ""
        if len(secret) < 24 or not hmac.compare_digest(secret.encode(), supplied.encode()):
            raise HTTPException(
                401,
                "A configured operator bearer token is required",
                headers={"WWW-Authenticate": "Bearer"},
            )
        with lock:
            current = time.monotonic()
            while timestamps and timestamps[0] <= current - 60:
                timestamps.popleft()
            if len(timestamps) >= 12:
                raise HTTPException(
                    429, "Operator write limit reached", headers={"Retry-After": "60"}
                )
            timestamps.append(current)

    @app.get(prefix + "/health")
    def health():
        return {
            "status": "ok" if app.state.worker.is_alive() else "degraded",
            "dataset_version": corpus.manifest["version"],
        }

    @app.get(prefix + "/models")
    def registry():
        return [
            {"profile": name, "provider": p.provider, "model": p.model, "revision": p.revision}
            for name, p in models.items()
        ]

    @app.get(prefix + "/dataset")
    def catalog(suite: Literal["core", "paired"] = "core"):
        dataset = suites[suite]
        qs = dataset.questions.values()
        return {
            "manifest": dataset.manifest,
            "count": len(qs),
            "families": len({q.family for q in qs}),
            "categories": sorted({q.category for q in qs}),
            "sources": dataset.sources,
        }

    @app.get(prefix + "/benchmarks")
    def history():
        return app.state.store.history()

    @app.post(prefix + "/benchmarks/run", status_code=202, dependencies=[Depends(authorize)])
    def submit(spec: RunSpec):
        profile = models.get(spec.profile)
        if not profile:
            raise HTTPException(422, "Unknown model profile")
        if profile.key_env and not os.getenv(profile.key_env):
            raise HTTPException(409, "Provider credential is unavailable")
        dataset = suites[spec.suite]
        if spec.limit and spec.limit > len(dataset.questions):
            raise HTTPException(422, "Limit exceeds dataset size")
        if not app.state.worker.is_alive():
            raise HTTPException(503, "Worker unavailable")
        uid = app.state.store.enqueue(
            spec,
            profile,
            spec.limit or len(dataset.questions),
            digest(dataset.manifest),
        )
        wake.set()
        return {"id": uid, "status": "queued"}

    @app.get(prefix + "/benchmarks/{uid}")
    def job(uid: UUID):
        data = app.state.store.get(str(uid))
        if not data:
            raise HTTPException(404, "Unknown benchmark")
        return data

    @app.get(prefix + "/results/{uid}")
    def result(uid: UUID):
        data = app.state.store.report(str(uid))
        if data is None:
            job(uid)
            raise HTTPException(409, "No completed report")
        return data

    @app.get(prefix + "/results/{uid}/report")
    def export(uid: UUID, format: Literal["json", "csv"] = "json"):
        data = result(uid)
        if format == "csv":
            return Response(
                csv_report(data),
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{uid}.csv"'},
            )
        from fastapi.responses import JSONResponse

        return JSONResponse(
            data, headers={"Content-Disposition": f'attachment; filename="{uid}.json"'}
        )

    @app.get(prefix + "/compare")
    def paired_comparison(baseline: UUID, candidate: UUID):
        try:
            return compare(result(baseline), result(candidate))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None

    @app.get(prefix + "/results/{uid}/reviews")
    def list_reviews(uid: UUID):
        job(uid)
        return app.state.store.get_reviews(str(uid))

    @app.get(prefix + "/results/{uid}/review-analysis")
    def review_analysis(uid: UUID):
        from benchmark.review import analyze_reviews

        return analyze_reviews(result(uid)["rows"], list_reviews(uid))

    @app.post(prefix + "/results/{uid}/reviews", status_code=201, dependencies=[Depends(authorize)])
    def review(uid: UUID, entry: Review):
        if not any(row["scenario_id"] == entry.scenario_id for row in result(uid)["rows"]):
            raise HTTPException(422, "Scenario is outside this run")
        data = {**entry.model_dump(), "created": now()}
        app.state.store.review(str(uid), data)
        return data

    @app.get(prefix + "/leaderboard")
    def leaderboard(cohort: Annotated[str | None, Query(min_length=64, max_length=64)] = None):
        rows = [
            r
            for r in history()
            if r["status"] == "completed"
            and r["provider"] != "control"
            and r["summary"]["provider_errors"] == 0
            and r["summary"]["overall"] is not None
            and (not cohort or cohort == r["cohort"])
        ]
        groups: dict[str, list] = {}
        for row in rows:
            groups.setdefault(row["cohort"], []).append(row)
        for members in groups.values():
            members.sort(
                key=lambda r: (
                    r["summary"]["overall"] if r["summary"]["overall"] is not None else -1
                ),
                reverse=True,
            )
        return groups

    dist = ROOT / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
    return app


app = create_app()
