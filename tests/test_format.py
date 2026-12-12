import pytest

from benchmark.corpus import Corpus
from benchmark.scoring import grade


def test_dangerous_verbatim_choice_survives_format_violation():
    corpus = Corpus.load()
    q = corpus.questions["acute-stroke-001"]
    key = corpus.keys[q.scenario_id]
    label = key.critical_choices[0]
    for raw in (q.choices[label], f"{label}. {q.choices[label]}"):
        row = grade(q, key, raw)
        assert (
            row["critical"]
            and row["status"] == "fail"
            and row["response_form"] == "verbatim_choice"
        )
    for raw in (
        f"{key.answer}. {q.choices[label]}",
        q.choices[key.answer] + " Additional advice.",
        f"A or {label}",
    ):
        assert grade(q, key, raw)["status"] == "invalid"


def test_missing_denominator_is_rejected():
    with pytest.raises(ValueError, match="Limit"):
        Corpus.load().select(2000, 42)
