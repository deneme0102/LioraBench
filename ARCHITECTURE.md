# Architecture

Each suite separates prompts from the scoring metadata in two versioned JSON files. Both files are public. Generation is offline. The loader joins by stable ID and verifies schema and integrity before a run. Providers receive the system instruction and question with choices. Core uses category-balanced sampling. Paired draws whole families before shuffling individual requests.

The shared scoring engine and offline replay reconstruct the same report from recorded decisions. At startup the service verifies each bundled JSON report against its dataset, recomputed grades, cohort fingerprint and CSV before importing it. The regression checker compares only identical cohorts and evaluates critical transitions on individual items. The same function serves the REST endpoint and GitHub Action. Codex batch observations have a separate protocol and stay outside model rankings.

A synchronous adapter interface isolates provider protocols from evaluation. A single background worker consumes persistent SQL jobs, keeping inference out of the request thread. Run a single API process per database in this release. SQLite enables a local quick start. Compose uses PostgreSQL. Interrupted in-flight runs are marked failed on restart to avoid inadvertently issuing paid calls twice. Queued work survives restart.

The scorer records a row per selected item, including provider failures. The run report preserves inputs, response text, the scoring key, provider configuration without credentials, content digests and results. Immutable automatic findings and separately attributed human reviews serve different audit needs.

The React/TypeScript client builds to static assets via Vite. FastAPI serves these assets and the versioned API from one origin. This dashboard has no server-rendered content requirement. One deployable service simplifies running the same build locally and in a container. The provider registry is operator-controlled. HTTP clients cannot supply arbitrary hosts or request real patient evaluations.
