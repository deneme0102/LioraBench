"""Re-score stored raw outputs with the installed rubric, without network access."""

import argparse
import hashlib
import json
from pathlib import Path

from benchmark.cli import save_report
from benchmark.corpus import ROOT, Corpus
from benchmark.engine import RunSpec, assemble_report
from benchmark.paired import INSTRUCTION, load_suite
from benchmark.scoring import SYSTEM, grade
from providers.chat import Profile


def replay(source: Path, corpus: Corpus) -> dict:
    content = source.read_bytes()
    original = json.loads(content)
    instruction = INSTRUCTION if corpus.manifest.get("design") == "paired-v1" else SYSTEM
    if original["dataset"] != corpus.manifest or original["system_prompt"] != instruction:
        raise ValueError("Dataset and recorded system instruction must match")
    spec = RunSpec.model_validate(original["spec"])
    questions = corpus.select(spec.limit, spec.seed)
    rows = []
    for q, old in zip(questions, original["rows"], strict=True):
        if not isinstance(old, dict) or not isinstance(old.get("raw"), (str, type(None))):
            raise TypeError("Invalid recorded response")
        if any(old[field] != value for field, value in q.model_dump().items()):
            raise ValueError("Recorded question differs from selected cohort")
        row = grade(q, corpus.keys[q.scenario_id], old["raw"], old["error"])
        for field in ("elapsed_ms", "model_version", "input_tokens", "output_tokens"):
            row[field] = old[field]
        if "attempts" in old:
            row["attempts"] = old["attempts"]
        rows.append(row)
    result = assemble_report(
        corpus,
        spec,
        Profile.model_validate(original["model"]),
        rows,
        original["started_at"],
        original["finished_at"],
    )
    result["replayed_from"] = {
        "id": original["id"],
        "method": original["method"],
        "sha256": hashlib.sha256(content).hexdigest(),
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "var" / "reports")
    args = parser.parse_args()
    suite = json.loads(args.report.read_text(encoding="utf-8"))["spec"].get("suite", "core")
    report = replay(args.report, load_suite(suite))
    print(save_report(report, args.out))
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
