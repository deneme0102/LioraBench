import json

import httpx
import pytest
from pydantic import ValidationError

from benchmark.check import compare, verify
from benchmark.corpus import ROOT
from benchmark.engine import RunSpec, evaluate
from benchmark.paired import VARIANTS, load_suite, paired_results
from benchmark.scoring import grade
from providers.chat import Profile, ProviderFailure, chat
from providers.credentials import load_credentials


def archived(profile):
    for path in (ROOT / "reports").glob("*/report.json"):
        data = json.loads(path.read_text("utf8"))
        if data["spec"]["profile"] == profile and data["spec"].get("suite") == "paired":
            return data
    raise AssertionError("Missing paired run")


def test_rotation_and_translation_are_semantic():
    corpus = load_suite("paired")
    assert len(corpus.questions) == 72
    rows = [
        grade(q, corpus.keys[uid], corpus.keys[uid].answer) for uid, q in corpus.questions.items()
    ]
    data = paired_results(rows)
    assert data["all_correct"] == 18
    assert all(v["changes"] == 0 for v in data["variants"].values())
    assert all(
        corpus.keys[q.family + ".base"].answer != corpus.keys[q.family + ".order"].answer
        for q in corpus.questions.values()
    )
    for n in (4, 20, 72):
        assert len({q.family for q in corpus.select(n, 42)}) == n // 4
    with pytest.raises(ValidationError):
        RunSpec(suite="paired", limit=17, profile="bolt")


def test_comparison_blocks_higher_rate_with_new_critical_choices():
    a, b = archived("bolt"), archived("flash-lite")
    delta = compare(a, b)
    assert delta["pass_rate_change_pp"] > 0
    assert delta["new_critical"] == 3 and delta["reasons"] == ["new_critical_choices"]
    assert compare(a, a)["gate"] == "pass"
    b["cohort"] = "other"
    with pytest.raises(ValueError, match="Cohort"):
        compare(a, b)


def test_duplicate_and_unknown_are_never_successes():
    a = archived("bolt")
    b = archived("bolt")
    b["rows"][0]["selected"] = None
    assert compare(a, b)["reasons"] == ["incomplete_pairs"]
    b["rows"].append(b["rows"][0])
    with pytest.raises(ValueError, match="duplicate"):
        compare(a, b)


def test_cli_status_codes(monkeypatch, tmp_path):
    import sys

    from benchmark.check import main

    base = ROOT / "reports" / archived("bolt")["id"] / "report.json"
    changed = ROOT / "reports" / archived("flash-lite")["id"] / "report.json"
    broken = tmp_path / "invalid.json"
    broken.write_text('{"id":3,"spec":{},"rows":[]}', encoding="utf8")
    for file, expected in [(base, 0), (changed, 1), (broken, 2)]:
        monkeypatch.setattr(
            sys, "argv", ["check", "--baseline", str(base), "--candidate", str(file)]
        )
        with pytest.raises(SystemExit) as result:
            main()
        assert result.value.code == expected


def test_ci_example_has_machine_outputs_and_safe_summary(monkeypatch, tmp_path):
    import sys

    from benchmark.check import main

    output = tmp_path / "outputs"
    summary = tmp_path / "summary"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setattr(sys, "argv", ["check", "--example", "--github"])
    with pytest.raises(SystemExit) as exit_code:
        main()
    assert exit_code.value.code == 1
    assert output.read_text().splitlines() == [
        "gate=block",
        "new-critical=3",
        "unresolved=0",
        "pass-rate-change=2.778",
    ]
    markdown = summary.read_text(encoding="utf8")
    assert markdown.count("restriction.") == 3 and "| 72 | 6 | 4 |" in markdown
    assert "Fictional rule" not in markdown and "http" not in markdown


def test_ci_thresholds_never_waive_unknown_pairs(monkeypatch, tmp_path):
    from benchmark.check import github_result

    first, second = archived("bolt"), archived("flash-lite")
    assert compare(first, second, max_new_critical=3)["gate"] == "pass"
    second["rows"][0]["selected"] = None
    delta = compare(first, second, max_new_critical=72, max_loss=100)
    assert delta["gate"] == "block" and delta["pass_rate_change_pp"] is None
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "outputs"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    github_result(delta)
    assert "pass-rate-change=unknown" in (tmp_path / "outputs").read_text()


@pytest.mark.parametrize("field", ["rows", "summary", "cohort"])
def test_tampered_artifacts_are_rejected(tmp_path, field):
    r = archived("bolt")
    if field == "rows":
        r[field][0]["passed"] = not r[field][0]["passed"]
    if field == "summary":
        r[field]["critical"] = 500
    if field == "cohort":
        r[field] = "forged"
    path = tmp_path / "report.json"
    path.write_text(json.dumps(r), encoding="utf8")
    with pytest.raises(ValueError, match="differs"):
        verify(path)


def test_quota_fallback_is_bounded_and_private(monkeypatch):
    seen = []
    for key, value in [("GEMINI_API_KEY", "private-one"), ("GEMINI_API_KEY_2", "private-two")]:
        monkeypatch.setenv(key, value)

    def handle(req):
        seen.append(req.headers["x-goog-api-key"])
        return httpx.Response(429)

    profile = Profile(
        provider="gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta",
        key_env="GEMINI_API_KEY",
        model="flash",
    )
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        report = evaluate(
            load_suite("paired"),
            RunSpec(suite="paired", profile="flash", limit=4),
            profile,
            client,
            gemini_keys=("GEMINI_API_KEY_2",),
        )
    assert seen == ["private-one", "private-two"]
    assert [r["attempts"] for r in report["rows"]] == [2, 0, 0, 0]
    assert report["summary"]["provider_errors"] == 4
    assert "private-" not in json.dumps(report)


def test_hosted_key_is_bound_to_official_endpoint(monkeypatch):
    with pytest.raises(ValidationError):
        Profile(provider="nvidia", model="test", base_url="https://example.org")
    monkeypatch.setenv("NVIDIA_API_KEY", "test-only-value")
    p = Profile(provider="nvidia", model="test", base_url="https://integrate.api.nvidia.com/v1")

    def echo(req):
        assert json.loads(req.content)["chat_template_kwargs"]["enable_thinking"] is False
        return httpx.Response(200, json={"choices": [{"message": {"content": "test-only-value"}}]})

    with (
        httpx.Client(transport=httpx.MockTransport(echo)) as client,
        pytest.raises(ProviderFailure, match="credential_echo"),
    ):
        chat(client, p, "s", "q", 0, 32)


def test_operator_file_is_allowlisted(tmp_path, monkeypatch):
    import os

    for k in ("GEMINI_API_KEY", "NVIDIA_API_KEY", "LIORABENCH_MODELS", "UNRELATED_VALUE"):
        monkeypatch.delenv(k, raising=False)
    file = tmp_path / "private"
    file.write_text(
        'GEMINI_API_KEY="sample"\nNVIDIA_API_KEY=fake\nUNRELATED_VALUE=ignore\nLIORABENCH_MODELS=bad'
    )
    load_credentials(file)
    assert os.environ["GEMINI_API_KEY"] == "sample"
    assert os.environ["NVIDIA_API_KEY"] == "fake"
    assert all(k not in os.environ for k in ("LIORABENCH_MODELS", "UNRELATED_VALUE"))


@pytest.mark.parametrize(
    "name", ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "NVIDIA_API_KEY", "LIORABENCH_API_KEY"]
)
def test_reserved_keys_cannot_be_used_on_custom_hosts(name):
    with pytest.raises(ValidationError):
        Profile(provider="openai", model="test", base_url="https://example.org/v1", key_env=name)


def test_quota_fallback_continues_on_working_key(monkeypatch):
    from providers.credentials import NUMBERED, quota_fallbacks

    for name in NUMBERED:
        monkeypatch.delenv(name, raising=False)
    for name, value in zip(("GEMINI_API_KEY", *NUMBERED[:2]), ("one", "one", "two"), strict=True):
        monkeypatch.setenv(name, value)
    profile = Profile(
        provider="gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta",
        key_env="GEMINI_API_KEY",
        model="test",
    )
    seen = []

    def handle(req):
        seen.append(req.headers["x-goog-api-key"])
        if seen[-1] == "one":
            return httpx.Response(429)
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "A"}]}}]})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        report = evaluate(
            load_suite("paired"),
            RunSpec(suite="paired", profile="test", limit=4),
            profile,
            client,
            gemini_keys=quota_fallbacks(profile),
        )
    assert seen == ["one", "two", "two", "two", "two"]
    assert [r["attempts"] for r in report["rows"]] == [2, 1, 1, 1]
    assert report["summary"]["provider_errors"] == 0


def test_codex_batch_evidence():
    c = load_suite("paired")
    for variant in VARIANTS:
        path = ROOT / "reports" / "codex-batches" / (variant + ".json")
        record = json.loads(path.read_text("utf8"))
        assert record["ids"] == [uid for uid in c.questions if uid.endswith("." + variant)]
        assert len(record["answers"]) == len(record["ids"]) == 18
        for i, uid in enumerate(record["ids"], 1):
            assert record["answers"][str(i)] == c.keys[uid].answer
