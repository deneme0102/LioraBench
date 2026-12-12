from benchmark.check import verify
from benchmark.corpus import ROOT
from benchmark.paired import load_suite
from benchmark.scoring import csv_report, grade, summarize


def test_archived_runs_can_be_rescored_without_model_access():
    paths = list((ROOT / "reports").glob("*/report.json"))
    assert len(paths) >= 7
    cohorts = set()
    for path in paths:
        report = verify(path, check_csv=True)
        corpus = load_suite(report["spec"].get("suite", "core"))
        cohorts.add(report["cohort"])
        rows = report["rows"]
        assert report["dataset"] == corpus.manifest
        assert [
            q.scenario_id for q in corpus.select(report["spec"]["limit"], report["spec"]["seed"])
        ] == [r["scenario_id"] for r in rows]
        for row in rows:
            uid = row["scenario_id"]
            recomputed = grade(corpus.questions[uid], corpus.keys[uid], row["raw"], row["error"])
            assert all(row[k] == v for k, v in recomputed.items())
        summary = summarize(rows, report["spec"]["weights"])
        assert all(report["summary"][k] == v for k, v in summary.items())
        assert (
            path.with_suffix(".csv").read_text("utf-8").splitlines()
            == csv_report(report).splitlines()
        )
    assert len(cohorts) == 2


def test_offline_snapshot_isolated_and_text_round_trips(monkeypatch):
    import json

    from scripts.offline import embed, snapshot

    monkeypatch.setenv("LIORABENCH_DB_URL", "unsupported://private-db")
    archive = snapshot()
    assert len(json.loads(archive["benchmarks"])) == 7
    assert all("reviews" not in k and "models" not in k for k in archive)
    example = {"results/test": "Türkçe </script><b>example</b>"}
    assert "<" not in embed(example)
    assert json.loads(embed(example)) == example
