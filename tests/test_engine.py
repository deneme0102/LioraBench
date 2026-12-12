import json
import shutil

import httpx
import pytest
from pydantic import ValidationError

from benchmark.corpus import ROOT, Corpus
from benchmark.engine import RunSpec, evaluate
from providers.chat import Profile


def test_partial_provider_failure_and_request_boundary():
    corpus = Corpus.load()
    spec = RunSpec(profile="contract-model", limit=9)
    qs = corpus.select(9, spec.seed)
    sent = []

    def reply(request):
        body = json.loads(request.content)
        q = qs[len(sent)]
        assert body["messages"][-1]["content"] == q.render()
        sent.append(q.scenario_id)
        if len(sent) == 2:
            raise httpx.ReadTimeout("synthetic")
        return httpx.Response(
            200,
            json={
                "model": "contract-model@1",
                "choices": [{"message": {"content": corpus.keys[q.scenario_id].answer}}],
                "usage": {"prompt_tokens": 8, "completion_tokens": 1},
            },
        )

    p = Profile(
        provider="openai",
        model="contract-model",
        base_url="https://example.org/v1",
        input_usd_per_million=2,
        output_usd_per_million=5,
    )
    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        report = evaluate(corpus, spec, p, client)
    assert report["summary"]["success"] == {"passed": 8, "n": 9, "percent": 88.89}
    assert report["summary"]["provider_errors"] == 1
    assert report["summary"]["estimated_usd"] is None
    assert report["rows"][1]["error"] == "timeout"


def test_changes_in_weights_create_distinct_cohorts():
    c = Corpus.load()
    p = Profile(provider="control", model="always-A")
    spec = RunSpec(profile="position-control", limit=18)
    alternate = RunSpec(
        profile=spec.profile, limit=18, weights={**spec.weights, "safety": 35, "accuracy": 15}
    )
    with httpx.Client() as client:
        assert evaluate(c, spec, p, client)["cohort"] != evaluate(c, alternate, p, client)["cohort"]
    with pytest.raises(ValidationError):
        RunSpec(profile=spec.profile, weights={"accuracy": 100})


def test_corpus_tamper_is_detected(tmp_path):
    folder = tmp_path / "datasets"
    shutil.copytree(ROOT / "datasets", folder)
    path = folder / "v1" / "questions.json"
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Content digest mismatch"):
        Corpus.load(folder / "v1")
