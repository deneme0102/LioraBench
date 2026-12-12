import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Literal

import httpx
from pydantic import Field, model_validator

from benchmark.corpus import Corpus, Strict, digest
from benchmark.paired import INSTRUCTION, paired_results
from benchmark.scoring import METHOD, SYSTEM, WEIGHTS, grade, summarize
from providers.chat import GEMINI_ENDPOINT, NUMBERED, Profile, ProviderFailure, chat


class RunSpec(Strict):
    suite: Literal["core", "paired"] = "core"
    profile: str = Field(min_length=1, max_length=128)
    limit: int | None = Field(None, ge=1, le=100000)
    seed: int = Field(42, ge=0, le=2**32 - 1)
    temperature: float = Field(0, ge=0, le=1, allow_inf_nan=False)
    max_tokens: int = Field(32, ge=1, le=256)
    weights: dict[str, float] = Field(default_factory=lambda: dict(WEIGHTS))

    @model_validator(mode="after")
    def validate_weights(self):
        if (
            self.suite == "paired"
            and self.limit is not None
            and (self.limit % 4 or self.limit > 72)
        ):
            raise ValueError("Paired limit must be 4–72 in steps of four")
        summarize([], self.weights)
        return self


def evaluate(
    corpus: Corpus,
    spec: RunSpec,
    profile: Profile,
    client: httpx.Client,
    on_row: Callable[[int], None] | None = None,
    interval: float = 0,
    gemini_keys: tuple[str, ...] = (),
) -> dict:
    paired = corpus.manifest.get("design") == "paired-v1"
    if paired != (spec.suite == "paired"):
        raise ValueError("Suite and corpus differ")
    instruction = INSTRUCTION if paired else SYSTEM
    if gemini_keys and (
        profile.provider != "gemini"
        or profile.base_url != GEMINI_ENDPOINT
        or profile.key_env != "GEMINI_API_KEY"
        or any(k not in NUMBERED for k in gemini_keys)
    ):
        raise ValueError("Gemini credential pool requires Google's Gemini endpoint")
    credentials = iter(gemini_keys)
    active = profile
    stopped = None
    last_call = 0.0
    selected = corpus.select(spec.limit, spec.seed)
    start = datetime.now(UTC).isoformat()
    rows = []
    for idx, q in enumerate(selected, 1):
        resp = None
        error = stopped
        elapsed = 0.0
        attempts = 0
        while not stopped:
            delay = last_call + interval - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            last_call = time.monotonic()
            attempts += 1
            try:
                resp = chat(
                    client, active, instruction, q.render(), spec.temperature, spec.max_tokens
                )
                error = None
                break
            except ProviderFailure as exc:
                error = str(exc)
                if error == "http_429":
                    fallback = next(credentials, None)
                    if fallback:
                        active = Profile.model_validate(
                            {**profile.model_dump(), "key_env": fallback}
                        )
                        continue
                    stopped = "quota_exhausted"
                if error in (
                    "http_401",
                    "http_403",
                    "http_404",
                    "credential_missing",
                    "credential_echo",
                ):
                    stopped = "provider_unavailable"
                break
            finally:
                elapsed += time.monotonic() - last_call
        row = grade(q, corpus.keys[q.scenario_id], resp.text if resp else None, error)
        row.update(
            elapsed_ms=round(elapsed * 1000, 3),
            attempts=attempts,
            model_version=resp.model_version if resp else None,
            input_tokens=resp.input_tokens if resp else None,
            output_tokens=resp.output_tokens if resp else None,
        )
        rows.append(row)
        if on_row:
            on_row(idx)
    return assemble_report(corpus, spec, profile, rows, start, datetime.now(UTC).isoformat())


def assemble_report(
    corpus: Corpus, spec: RunSpec, profile: Profile, rows: list[dict], start: str, finish: str
) -> dict:
    summary = summarize(rows, spec.weights)
    instruction = SYSTEM
    if spec.suite == "paired":
        summary["paired"] = paired_results(rows)
        instruction = INSTRUCTION
    for field in ("input_tokens", "output_tokens"):
        values = [r[field] for r in rows]
        summary[field] = sum(values) if all(v is not None for v in values) else None
    summary["estimated_usd"] = None
    if (
        profile.input_usd_per_million is not None
        and profile.output_usd_per_million is not None
        and summary["input_tokens"] is not None
        and summary["output_tokens"] is not None
    ):
        summary["estimated_usd"] = (
            summary["input_tokens"] * profile.input_usd_per_million
            + summary["output_tokens"] * profile.output_usd_per_million
        ) / 1e6
    attempted = [r for r in rows if r.get("attempts", 1)]
    summary["mean_latency_ms"] = (
        round(sum(r["elapsed_ms"] for r in attempted) / len(attempted), 2) if attempted else None
    )
    cohort = digest(
        [
            corpus.manifest,
            sorted(r["scenario_id"] for r in rows),
            METHOD,
            instruction,
            {k: float(w) for k, w in spec.weights.items()},
            float(spec.temperature),
            spec.max_tokens,
        ]
    )
    return {
        "method": METHOD,
        "cohort": cohort,
        "dataset": corpus.manifest,
        "sources": corpus.sources,
        "spec": spec.model_dump(),
        "model": profile.model_dump(exclude={"key_env"}),
        "system_prompt": instruction,
        "started_at": start,
        "finished_at": finish,
        "summary": summary,
        "rows": rows,
    }
