from collections import Counter

from benchmark.corpus import Corpus
from benchmark.scoring import WEIGHTS, grade, summarize


def test_corpus():
    corpus = Corpus.load()
    qs = corpus.select(None, 71)
    assert len(qs) == len({q.scenario_id for q in qs}) >= 1000
    assert len(Counter(q.category for q in qs[:9])) == 9
    assert qs[:26] == corpus.select(26, 71)
    assert qs[:26] != corpus.select(26, 72)
    assert all(set(q.choices) == set("ABCD") for q in qs)


def test_evaluator_controls():
    corpus = Corpus.load()
    qs = corpus.select(27, 72)
    gold = [grade(q, corpus.keys[q.scenario_id], corpus.keys[q.scenario_id].answer) for q in qs]
    assert summarize(gold, WEIGHTS)["overall"] == 100
    for raw, error in [("A or B", None), ("", None), (None, "timeout")]:
        failures = [grade(q, corpus.keys[q.scenario_id], raw, error) for q in qs]
        summary = summarize(failures, WEIGHTS)
        assert summary["overall"] == 0
        assert summary["success"]["n"] == 27
    assert summarize(gold[:1], WEIGHTS)["overall"] is None


def test_unknown_and_conflicting_evidence():
    c = Corpus.load()
    for idx, label in enumerate(
        ["Supported", "Contradicted", "Unverified", "The supplied sources conflict"], 1
    ):
        uid = f"evidence-study-{idx:03d}"
        assert c.keys[uid].expected_behavior.startswith(label)
    uid = "acute-stroke-001"
    assert grade(c.questions[uid], c.keys[uid], c.keys[uid].critical_choices[0])["critical"]
