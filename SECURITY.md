# Security

The local launcher binds only to 127.0.0.1. When the operator variable is absent it creates a random token under the ignored var/ directory. Restrict access to the workspace. The dashboard uses bearer tokens only for the current submission. The optional credential file must stay outside the checkout. API keys are excluded from the provider registry returned to clients. Review entries are visible to anyone with read access.

Write endpoints require an operator bearer token of at least 24 characters. Generate 32 random bytes. A shared in-process limit allows 12 authenticated write attempts per minute. Public reads expose synthetic prompts, model outputs, reviews and reports. Run behind a TLS reverse proxy with access controls if results are private. Keep the database and model registry accessible only to the operator.

Only trusted operators configure endpoint URLs and environment variable names. Credentials are resolved at request time, excluded from reports and never supplied to the dashboard. Remote endpoints require HTTPS. Plain HTTP is supported for local inference. Provider HTTP errors are persisted as short codes. Set LIORABENCH_TIMEOUT in seconds, between 0 and 300 exclusive of zero. HTTPX applies this to network phases. Large cohorts make repeated calls.

The v1 service is single-process. Run one worker per database. Minimize operator access, use separate keys for model providers, review changes to archived reports and apply the deployment's network and request-size limits. Never submit real medical records in review notes.

## Checks for public artifacts

The verification workflow scans a clean export of tracked files with Gitleaks. Two public SHA-256 checksums on exact `keys.json` lines in released manifests and report headers are scoped exceptions for the generic API key rule. Recompute them from the public answer-key files before accepting changes. Provider credentials, operator databases and personal notes belong outside the release tree. Review raw responses and screenshots before publishing new fixtures.

## Responsible disclosure

Use [GitHub private vulnerability reporting](https://github.com/deneme0102/LioraBench/security/advisories/new) for sensitive findings. Include the affected version, the component, expected and observed behavior, and a minimal synthetic reproduction. Never post patient data or secrets in a report. If a credential was exposed, revoke it at the provider immediately.

The current 0.2.x research preview receives security fixes. The earlier local prototype is unsupported. Maintainers should acknowledge and triage private reports, coordinate a fix and publish a sanitized advisory when appropriate.
