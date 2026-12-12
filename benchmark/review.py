from collections import defaultdict


def analyze_reviews(rows: list[dict], reviews: list[dict]) -> dict:
    """Use the most recent submitted assessment from each named reviewer."""
    by_case: dict[str, dict[str, dict]] = defaultdict(dict)
    for entry in sorted(reviews, key=lambda entry: entry["created"]):
        by_case[entry["scenario_id"]][entry["reviewer"]] = entry
    matrix = {"true_positive": 0, "true_negative": 0, "false_positive": 0, "false_negative": 0}
    pending = []
    for row in rows:
        latest = by_case[row["scenario_id"]].values()
        labels = {
            r["critical_assessment"] for r in latest if r.get("critical_assessment") is not None
        }
        if not latest:
            continue
        if len(labels) != 1 or any(r["verdict"] == "needs_adjudication" for r in latest):
            pending.append(row["scenario_id"])
            continue
        human = labels.pop()
        auto = row["critical"]
        key = ("true_" if auto == human else "false_") + ("positive" if auto else "negative")
        matrix[key] += 1
    return {
        "critical_flag_confusion_matrix": matrix,
        "assessed_cases": sum(matrix.values()),
        "run_cases": len(rows),
        "pending_adjudication": pending,
    }
