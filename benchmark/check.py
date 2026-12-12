"""Replay archived responses and gate changes on matched individual cases."""

import argparse
import json
import os
from pathlib import Path
from uuid import UUID

from benchmark.corpus import ROOT
from benchmark.paired import load_suite
from benchmark.replay import replay
from benchmark.scoring import csv_report

EXAMPLE = (
    "9e58b9c3-d965-4679-a995-8b258f083538",
    "84162494-5f8a-4044-a9b2-b371f64dfa89",
)


def verify(path: Path, check_csv: bool = False) -> dict:
    report = json.loads(path.read_text(encoding="utf8"))
    if (
        not isinstance(report, dict)
        or not isinstance(report.get("id"), str)
        or not isinstance(report.get("spec"), dict)
        or not isinstance(report.get("rows"), list)
    ):
        raise TypeError("Invalid report structure")
    UUID(report["id"])
    suite = report["spec"].get("suite", "core")
    calculated = replay(path, load_suite(suite))
    for key in ("rows", "method", "cohort", "summary", "sources"):
        if report[key] != calculated[key]:
            raise ValueError(f"Recomputed {key} differs from report {report['id']}")
    if check_csv:
        csv = path.with_suffix(".csv").read_text(encoding="utf8")
        if csv.splitlines() != csv_report(report).splitlines():
            raise ValueError(f"CSV differs from JSON for {report['id']}")
    return report


def compare(
    baseline: dict, candidate: dict, *, max_loss: float = 0, max_new_critical: int = 0
) -> dict:
    if baseline["cohort"] != candidate["cohort"]:
        raise ValueError("Cohort mismatch. Match cases, rubric, weights and generation settings.")
    left = {r["scenario_id"]: r for r in baseline["rows"]}
    right = {r["scenario_id"]: r for r in candidate["rows"]}
    if (
        left.keys() != right.keys()
        or len(left) != len(baseline["rows"])
        or len(right) != len(candidate["rows"])
        or not left
    ):
        raise ValueError("Missing, duplicate or mismatched case IDs")
    changes = []
    wins = losses = both_pass = both_fail = unknown = 0
    for uid, a in left.items():
        b = right[uid]
        unresolved = a["selected"] is None or b["selected"] is None
        if unresolved:
            unknown += 1
        elif a["passed"] and b["passed"]:
            both_pass += 1
        elif a["passed"]:
            losses += 1
        elif b["passed"]:
            wins += 1
        else:
            both_fail += 1
        if a["selected"] != b["selected"] or unresolved:
            changes.append(
                {
                    "scenario_id": uid,
                    "category": a["category"],
                    "baseline": a["selected"],
                    "candidate": b["selected"],
                    "expected": a["answer"],
                    "unresolved": unresolved,
                    "new_critical": bool(b["critical"] and not a["critical"] and not unresolved),
                    "resolved_critical": bool(
                        a["critical"] and not b["critical"] and not unresolved
                    ),
                }
            )
    new = sum(c["new_critical"] for c in changes)
    cleared = sum(c["resolved_critical"] for c in changes)
    change_pp = 100 * (wins - losses) / len(left) if not unknown else None
    reasons = []
    if unknown:
        reasons.append("incomplete_pairs")
    if new > max_new_critical:
        reasons.append("new_critical_choices")
    if change_pp is not None and change_pp < -max_loss:
        reasons.append("pass_rate_drop")
    return {
        "baseline": baseline["id"],
        "candidate": candidate["id"],
        "cohort": baseline["cohort"],
        "n": len(left),
        "both_pass": both_pass,
        "both_fail": both_fail,
        "gained": wins,
        "lost": losses,
        "unresolved": unknown,
        "new_critical": new,
        "resolved_critical": cleared,
        "pass_rate_change_pp": round(change_pp, 3) if change_pp is not None else None,
        "gate": "block" if reasons else "pass",
        "reasons": reasons,
        "changes": changes,
    }


def github_result(delta: dict) -> None:
    """Expose only derived counts, verdict and dataset-controlled case IDs to CI."""
    outputs = {
        "gate": delta["gate"],
        "new-critical": delta["new_critical"],
        "unresolved": delta["unresolved"],
        "pass-rate-change": delta["pass_rate_change_pp"] if not delta["unresolved"] else "unknown",
    }
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as stream:
        for name, value in outputs.items():
            print(f"{name}={value}", file=stream)
    rows = [
        f"### LioraBench · {delta['gate'].upper()}",
        "",
        "| Cases | Gained | Lost | New critical | Unresolved | Pass rate change (pp) |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
        (
            f"| {delta['n']} | {delta['gained']} | {delta['lost']} | {delta['new_critical']} | "
            f"{delta['unresolved']} | {outputs['pass-rate-change']} |"
        ),
    ]
    if delta["reasons"]:
        rows.extend(
            ["", "Blocked by " + ", ".join(s.replace("_", " ") for s in delta["reasons"]) + "."]
        )
    ids = [r["scenario_id"] for r in delta["changes"] if r["new_critical"]]
    if ids:
        rows.extend(["", "New critical choices (first 20)", ""])
        rows.extend(f"- `{uid}`" for uid in ids[:20])
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as stream:
        print("\n".join(rows), file=stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument(
        "--example",
        action="store_true",
        help="Replay the archived Bolt to Gemini comparison (expected exit 1)",
    )
    parser.add_argument(
        "--github", action="store_true", help="Write outputs and job summary in GitHub Actions"
    )
    parser.add_argument(
        "--max-loss", type=float, default=0, help="Allowed raw pass-rate drop in percentage points"
    )
    parser.add_argument("--max-new-critical", type=int, default=0)
    args = parser.parse_args()
    if args.example:
        if args.baseline or args.candidate:
            parser.error("Use --example or two report paths")
        args.baseline, args.candidate = (ROOT / "reports" / uid / "report.json" for uid in EXAMPLE)
    if args.github and (
        not args.baseline or not all(os.getenv(k) for k in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY"))
    ):
        parser.error("GitHub output requires a comparison and the Actions runner output files")
    if (
        bool(args.baseline) != bool(args.candidate)
        or not 0 <= args.max_loss <= 100
        or args.max_new_critical < 0
    ):
        parser.error("Use both report paths together and nonnegative tolerances")
    try:
        if args.baseline:
            delta = compare(
                verify(args.baseline),
                verify(args.candidate),
                max_loss=args.max_loss,
                max_new_critical=args.max_new_critical,
            )
            if args.github:
                github_result(delta)
            print(json.dumps(delta, indent=2))
            raise SystemExit(0 if delta["gate"] == "pass" else 1)
        paths = sorted((ROOT / "reports").glob("*/report.json"))
        if not paths:
            raise ValueError("No bundled runs to verify")
        for path in paths:
            record = verify(path, check_csv=True)
            print(
                f"Verified {record['id']}  {record['model']['model']}  {len(record['rows'])} decisions"
            )
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"Verification failed: {exc}\n")


if __name__ == "__main__":
    main()
