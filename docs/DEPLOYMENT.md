# Local deployment and API

Use synthetic scenarios only. The read-only [public archive](https://deneme0102.github.io/LioraBench/) contains a snapshot of the seven bundled runs. A local installation also supports submissions and review. Its read endpoints have no authentication. Keep it on loopback unless you have added appropriate access controls.

## SQLite

Follow the [build instructions](../README.md#explore-the-dashboard) and run `uv run python -m backend.local`. The launcher listens on 127.0.0.1, creates `var/liorabench.db` and imports the verified evidence. It uses `LIORABENCH_API_KEY` if set. Otherwise it creates a random operator token in `var/operator.token`. Use this value for the write forms. Do not paste a provider key into the dashboard.

To use the bundled hosted profiles, pass `--credentials` with a path to an external provider file. See [provider setup](MODEL_INTEGRATION.md) for quota handling and costs.

## Docker Compose with PostgreSQL 17

Create a project-local `.env` from [the blank template](../.env.example). Set `POSTGRES_PASSWORD` and `LIORABENCH_API_KEY` to different random hexadecimal values. One way to generate each value is `python -c "import secrets; print(secrets.token_hex(32))"`. Keep the file private and separate from other projects. The default registry exposes a local control. Choose `LIORABENCH_MODELS=/app/config/hosted.json` only if you want the hosted profiles.

```sh
docker compose up --build --wait
docker compose ps
```

The application serves the dashboard and API on [localhost](http://127.0.0.1:8000). The database has no published port. Stop the services with `docker compose down`. The named volume retains runs and reviews. Back it up before upgrading. Use one API process per database. Startup marks interrupted runs as failed so that paid requests are not automatically repeated.

## Submit an offline control

Start the service and set the operator token in your client shell. The example below reads the default SQLite launcher's token without printing it. For Compose use the matching operator value configured for the service.

```sh
export LIORABENCH_API_KEY="$(cat var/operator.token)"
curl --fail-with-body http://127.0.0.1:8000/api/v1/benchmarks/run \
  -H "Authorization: Bearer $LIORABENCH_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"profile":"position-control","suite":"paired","limit":8,"seed":42}'
```

The response includes a job ID. Poll `GET /api/v1/benchmarks/{id}` until completed or failed. A completed run can still contain provider failures. Check coverage before using it in a comparison.

| GET route under `/api/v1` | Result |
| --- | --- |
| `/health`, `/models` | Worker health and registered profiles |
| `/dataset?suite=paired` | Version, counts, file digests and reference register |
| `/benchmarks`, `/benchmarks/{id}` | Run history and progress |
| `/results/{id}` | Complete auditable report |
| `/results/{id}/report?format=csv` | Selected report fields |
| `/leaderboard` | Completed runs grouped by cohort |
| `/compare?baseline={id}&candidate={id}` | Item-level changes and regression verdict |
| `/results/{id}/reviews`, `/results/{id}/review-analysis` | Annotations, disagreement and pending cases |

[Interactive API](http://127.0.0.1:8000/docs) · [OpenAPI schema](http://127.0.0.1:8000/openapi.json) · [Security](../SECURITY.md)

## Portable dashboard

After building the frontend, run `uv run python -m scripts.offline`. Open `var/LioraBench.html` directly in a browser. The builder imports the bundled reports into a temporary database and embeds the UI, fonts, logo, licenses and results. It excludes the operator database and review notes. Review changes under `reports/` before distributing the file. Links to external sources require a connection.
