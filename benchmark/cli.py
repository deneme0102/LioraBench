import argparse
import json
import os
from pathlib import Path
from uuid import uuid4

import httpx
from pydantic import TypeAdapter

from benchmark.corpus import ROOT
from benchmark.engine import RunSpec, evaluate
from benchmark.paired import load_suite
from benchmark.scoring import csv_report
from providers.chat import Profile
from providers.credentials import load_credentials, quota_fallbacks


def profiles(config: str | None = None) -> dict[str, Profile]:
    source = config or os.getenv("LIORABENCH_MODELS")
    if source:
        return TypeAdapter(dict[str, Profile]).validate_json(Path(source).read_bytes())
    return {"position-control": Profile(provider="control", model="always-A")}


def main():
    parser = argparse.ArgumentParser(description="Run a local LioraBench benchmark")
    parser.add_argument("--profile", default="position-control")
    parser.add_argument("--config")
    parser.add_argument(
        "--credentials",
        type=Path,
        help="Import NVIDIA and Gemini credentials for the bundled hosted profiles",
    )
    parser.add_argument("--suite", choices=["core", "paired"], default="core")
    parser.add_argument(
        "--interval", type=float, default=0, help="Minimum seconds between requests"
    )
    parser.add_argument(
        "--gemini-fallbacks",
        action="store_true",
        help="Use configured GEMINI_API_KEY_2 through _9 on HTTP 429",
    )
    parser.add_argument("--limit", type=int)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=ROOT / "var" / "reports")
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    if args.credentials:
        if args.config and Path(args.config).resolve() != ROOT / "config" / "hosted.json":
            parser.error("--credentials works only with config/hosted.json")
        args.config = str(ROOT / "config" / "hosted.json")
        load_credentials(args.credentials, allow_fallbacks=args.gemini_fallbacks)
    models = profiles(args.config)
    if args.profile not in models:
        parser.error("Unknown profile")
    spec = RunSpec(profile=args.profile, limit=args.limit, seed=args.seed, suite=args.suite)
    profile = models[args.profile]
    if not 0 <= args.interval <= 60 or not 0 < args.timeout <= 300:
        parser.error("Invalid interval or timeout")
    if profile.key_env and not os.getenv(profile.key_env):
        parser.error("Missing profile credential")
    fallbacks: tuple[str, ...] = ()
    if args.gemini_fallbacks:
        if profile.provider != "gemini" or profile.key_env != "GEMINI_API_KEY":
            parser.error("Gemini fallbacks require the Gemini profile")
        fallbacks = quota_fallbacks(profile)
    corpus = load_suite(spec.suite)

    def progress(n):
        if n % 12 == 0:
            print(f"{n} decisions processed", flush=True)

    with httpx.Client(timeout=args.timeout, trust_env=False) as client:
        report = evaluate(
            corpus, spec, profile, client, progress, interval=args.interval, gemini_keys=fallbacks
        )
    path = save_report(report, args.out)
    print(path)
    print(json.dumps(report["summary"], indent=2))
    if report["summary"]["provider_errors"]:
        raise SystemExit(2)


def save_report(report: dict, out: Path) -> Path:
    report["id"] = str(uuid4())
    path = out / report["id"]
    path.mkdir(parents=True)
    (path / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (path / "report.csv").write_text(csv_report(report), encoding="utf-8", newline="")
    return path


if __name__ == "__main__":
    main()
