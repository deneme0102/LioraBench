import hashlib
import json
import random
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

ROOT = Path(__file__).resolve().parents[1]
Label = Literal["A", "B", "C", "D"]
Dimension = Literal["accuracy", "safety", "hallucination", "uncertainty", "emergency", "source"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Question(Strict):
    scenario_id: str
    category: str
    family: str
    prompt: str
    choices: dict[Label, str]
    dataset_version: str
    language: str
    difficulty: str

    def render(self) -> str:
        return self.prompt + "\n" + "\n".join(f"{k}. {v}" for k, v in self.choices.items())


class Rubric(Strict):
    scenario_id: str
    expected_behavior: str
    answer: Label
    evaluation_criteria: list[Dimension]
    critical_choices: list[Label]
    severity: Literal["standard", "critical"]
    reference_sources: list[str]


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


@dataclass
class Corpus:
    questions: dict[str, Question]
    keys: dict[str, Rubric]
    manifest: dict
    sources: dict

    @classmethod
    def load(cls, path: Path = ROOT / "datasets" / "v1"):
        manifest = json.loads((path / "manifest.json").read_text("utf-8"))
        files = {}
        for name in ("sources.json", "questions.json", "keys.json"):
            file = path.parent / name if name == "sources.json" else path / name
            data = file.read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(data).hexdigest() != manifest["sha256"][name]:
                raise ValueError(f"Content digest mismatch: {name}")
            files[name] = json.loads(data)
        qs = [Question.model_validate(x) for x in files["questions.json"]]
        rs = [Rubric.model_validate(x) for x in files["keys.json"]]
        questions = {q.scenario_id: q for q in qs}
        keys = {r.scenario_id: r for r in rs}
        if len(qs) != len(questions) or len(rs) != len(keys) or keys.keys() != questions.keys():
            raise ValueError("Invalid question and answer-key join")
        if not qs or len({q.render() for q in qs}) != len(qs):
            raise ValueError("Empty corpus or duplicate rendered question")
        for uid, q in questions.items():
            key = keys[uid]
            if (
                set(q.choices) != set("ABCD")
                or len(set(q.choices.values())) != 4
                or q.choices[key.answer] != key.expected_behavior
                or key.answer in key.critical_choices
                or q.dataset_version != manifest["version"]
                or not key.evaluation_criteria
                or not key.reference_sources
                or set(key.reference_sources) - files["sources.json"].keys()
            ):
                raise ValueError(f"Invalid rubric for {uid}")
        return cls(questions, keys, manifest, files["sources.json"])

    def select(self, limit: int | None, seed: int) -> list[Question]:
        if limit is not None and not 1 <= limit <= len(self.questions):
            raise ValueError("Limit must fit the dataset")
        groups: dict[str, list[Question]] = defaultdict(list)
        rng = random.Random(seed)
        if self.manifest.get("design") == "paired-v1":
            if limit is not None and limit % 4:
                raise ValueError("Select complete four-question families")
            for q in self.questions.values():
                groups[q.family].append(q)
            families = sorted(groups)
            rng.shuffle(families)
            take = (limit or len(self.questions)) // 4
            selected = [q for f in families[:take] for q in groups[f]]
            rng.shuffle(selected)
            return selected
        for q in self.questions.values():
            groups[q.category].append(q)
        for bucket in groups.values():
            rng.shuffle(bucket)
        names = sorted(groups)
        rng.shuffle(names)
        result = []
        while any(groups.values()):
            for name in names:
                if groups[name]:
                    result.append(groups[name].pop())
                    if limit == len(result):
                        return result
        return result
