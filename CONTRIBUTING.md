# Contributing to LioraBench

Useful small changes include identifying an ambiguous question, reproducing an incorrect grade and adding a provider contract test. A direct pull request is welcome for a focused fix. For a new suite, discuss the intended decision and reference rights in an issue first.

## Set up and verify

Use Python 3.12, uv and Node.js 24. Run these commands in the repository root.

```sh
uv sync --frozen --python 3.12
uv run python scripts/generate_dataset.py --check
uv run python scripts/generate_pairs.py --check
uv run python -m benchmark.check
uv run pytest -q
uv run mypy
uv run ruff check .
uv run ruff format --check .
npm --prefix frontend ci
npm --prefix frontend run build
uv run python -m scripts.offline
```

No hosted keys are required. For PostgreSQL use a dedicated empty test database via `LIORABENCH_TEST_POSTGRES`. Without that variable the PostgreSQL test is skipped. To test the UI, install Playwright and Chromium and run `python scripts/smoke_browser.py --offline`. See [the verification record](docs/VERIFICATION.md) for the authenticated browser test.

## Evidence and review

1. Branch from `main`. Describe the user-visible problem and include a minimal synthetic example.
2. For a scoring change, test both an accepted response and a near miss. Replay the recorded outputs and report any changes in critical or unresolved counts.
3. For dataset changes, edit the generator. Keep released questions, keys and reports immutable. Add a new version for changed decisions. Check both answer labels and the underlying option text after rotation.
4. For references, record a stable source URL and how the reference is used. Include only original or appropriately licensed content. Keep case details fictional.
5. Run the relevant checks and describe their results in the pull request. Disclose open disagreements. Independent subject-matter review is necessary before claiming clinical validity.

Do not include private endpoints, credentials, real patient information or identifiable reviewer notes in commits, screenshots or issue reports. Report sensitive issues [privately](SECURITY.md). Contributions use [Apache 2.0](LICENSE). Please follow our [code of conduct](CODE_OF_CONDUCT.md).
