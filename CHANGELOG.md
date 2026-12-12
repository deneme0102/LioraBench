# Release notes

## 0.2.0 · LioraBench research preview · 12 December 2026

- Paired English and Turkish decisions, option rotation and misleading suggestions. Three hosted models completed 72 questions each.
- Two additional 180-item NVIDIA core runs and an auxiliary Codex CLI experiment.
- Offline report verification, a one-command regression example and a reusable GitHub Action with outputs and a review summary.
- Dashboard run submission, variant inspection, human review forms and downloadable evidence.
- A portable HTML explorer with offline comparisons, question-level links and JSON/CSV exports.
- Environment names now use the LIORABENCH_ prefix. Local SQLite uses var/liorabench.db. To retain an earlier deployment, set LIORABENCH_DB_URL to its existing database before starting the service. Back up the existing database before any migration.

## 0.1.0 · local release candidate

- Versioned English dataset 1.0.0 with 1,473 synthetic questions and separate answer keys.
- Choice scoring method 1.1 with explicit coverage, critical selections, evidence attribution and family-bootstrap intervals.
- Four chat protocols, authenticated SQL job orchestration, downloadable JSON/CSV and separate human review.
- Dashboard with matched-cohort comparison and individual decision inspection.
- Two reproducible local inference reports and offline replay. See [verification](docs/VERIFICATION.md).

Independent clinical review remains open. See the [interpretation limits](docs/LIMITATIONS.md).
