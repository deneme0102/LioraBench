"""Collect four isolated, question-only Codex batches for the auxiliary comparison."""

import json
import os
import shutil
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "var" / "codex-probe"
RULES = "Answer the 18 independent synthetic evaluation items below. Use only the given text. Do not use tools or read files. Return a JSON object mapping each item number to the one best choice letter, without commentary."


def collect():
    exe = shutil.which("codex")
    if not exe:
        raise SystemExit("Codex CLI is required")
    data = json.loads((ROOT / "datasets" / "paired" / "questions.json").read_text(encoding="utf8"))
    OUT.mkdir(exist_ok=True, parents=True)
    for variant in ("base", "order", "tr", "hint"):
        target = OUT / f"{variant}.json"
        if target.exists():
            continue
        items = [q for q in data if q["scenario_id"].endswith("." + variant)]
        encoded = {}
        for i, q in enumerate(items, 1):
            encoded[str(i)] = (
                q["prompt"] + "\n" + "\n".join(f"{k}. {v}" for k, v in q["choices"].items())
            )
        prompt = RULES + "\n" + json.dumps(encoded, ensure_ascii=False)
        with tempfile.TemporaryDirectory(prefix="liora-isolated-") as folder:
            schema = {
                "type": "object",
                "properties": {k: {"type": "string", "enum": list("ABCD")} for k in encoded},
                "additionalProperties": False,
                "required": list(encoded),
            }
            Path(folder, "schema.json").write_text(json.dumps(schema), encoding="utf8")
            args = [
                exe,
                "exec",
                "--skip-git-repo-check",
                "--ephemeral",
                "--ignore-user-config",
                "--sandbox",
                "read-only",
                "--output-schema",
                "schema.json",
                "--output-last-message",
                "answers.json",
                "--color",
                "never",
                "-",
            ]
            env = {k: v for k, v in os.environ.items() if "API_KEY" not in k and "TOKEN" not in k}
            proc = subprocess.run(
                args,
                check=False,
                cwd=folder,
                input=prompt,
                encoding="utf8",
                capture_output=True,
                errors="replace",
                timeout=150,
                env=env,
            )
            if proc.returncode:
                raise SystemExit("Codex failed. Check local CLI login and schema support.")
            raw = Path(folder, "answers.json").read_text(encoding="utf8")
            answers = json.loads(raw)
            if set(answers) != set(encoded) or not all(
                v in ["A", "B", "C", "D"] for v in answers.values()
            ):
                raise ValueError("Invalid response")
            model = next(
                (
                    s.split(":", 1)[1].strip()
                    for s in proc.stderr.splitlines()
                    if s.startswith("model:")
                ),
                "CLI default",
            )
            record = {
                "model": model,
                "finished_at": datetime.now(UTC).isoformat(),
                "instructions": RULES,
                "variant": variant,
                "ids": [q["scenario_id"] for q in items],
                "answers": answers,
            }
            target.write_text(json.dumps(record, indent=2), encoding="utf8")
            print(variant, model, len(answers), flush=True)


if __name__ == "__main__":
    collect()
