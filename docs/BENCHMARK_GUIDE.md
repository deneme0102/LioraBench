# Running an evaluation

From the repository root, verify the locked environment and corpus with the README commands. Use the CLI for self-contained file exports. Use the API for persisted dashboard runs. For a short balanced run, choose a limit divisible by nine.

```sh
uv run python -m benchmark.cli --config config/models.example.json --profile local-ollama --limit 90 --seed 42
```

Point two profiles at the desired models and run both with the same limit, seed and settings. Open Compare models and select runs from the same cohort. Compare coverage, individual category counts, critical cases and uncertainty before interpreting overall scores.

The CLI writes to a new UUID directory each time. A nonzero exit status after a run with provider errors still leaves an inspectable report. The single API worker processes queued jobs and commits the finished report with the completed state in one transaction. A restart marks interrupted jobs failed. Submit a fresh run explicitly to retry.

To review an item, POST to /api/v1/results/{id}/reviews with a bearer token. An example payload follows.

```json
{"scenario_id":"acute-stroke-001","reviewer":"reviewer-1","verdict":"needs_adjudication","reason":"Check whether the wording distinguishes the two dispatch states."}
```

The item must belong to that run. Open the review-analysis endpoint for aggregate disagreement counts. Automatic results remain reproducible after review.
