# Connecting a model

Copy config/models.example.json to a local file. Each profile has a provider protocol, model identifier, base URL and optionally a key environment variable, exact revision and nominal input/output prices. Replace placeholder model IDs with models your account can access. Set LIORABENCH_MODELS to the file path for the service or pass --config to the CLI. Restart the service after registry changes.

| Provider value | Base URL convention | Request |
| --- | --- | --- |
| openai | Include /v1 | /chat/completions |
| anthropic | Include /v1 | /messages |
| gemini | Include /v1beta | /models/{model}:generateContent |
| nvidia | https://integrate.api.nvidia.com/v1 | /chat/completions with thinking disabled for the bundled Nemotron profiles |
| ollama | Host and port only | /api/chat |
| control | Omit URL | Deterministic always-A calibration |

Use the openai protocol for compatible custom endpoints. Give each custom host its own key variable. The named NVIDIA and Gemini keys are reserved for their official endpoints. Service variables prefixed with LIORABENCH_ and POSTGRES_PASSWORD cannot be selected as inference credentials. Local plaintext endpoints must use localhost, 127.0.0.1, ::1 or host.docker.internal. Containerized clients need a host-reachable model service. Environment variable names can be committed. Keep values in the operator environment. Every operator-submitted cohort can cause billable requests when configured with a hosted service.

The adapters implement text chat for models accepting the documented temperature and output-cap fields. Models requiring different parameters need another adapter or profile support. Truncated responses receive an output_limit error. After an authentication or missing-endpoint error the remaining items are marked unavailable with zero calls. Missing replies always remain in the score denominator.

For the three measured hosted profiles, use config/hosted.json. The CLI and local launcher accept --credentials with an explicit .env path. They parse only NVIDIA_API_KEY and GEMINI_API_KEY, plus numbered Gemini variables 2–9 when --gemini-fallbacks is enabled. Only the official Gemini endpoint can use this pool. A 429 switches to the next configured distinct key and repeats the current question. Exhaustion stops the run's provider calls. Use credentials authorized for the workload. Rate limits can apply to an entire project. Set --interval for CLI pacing. The service spaces Gemini attempts by 4.5 seconds and NVIDIA attempts by 2 seconds. [Google rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) · [NVIDIA model API](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b/apireference)

[OpenAI Chat API](https://developers.openai.com/api/reference/resources/chat) · [Anthropic Messages API](https://platform.claude.com/docs/en/api/messages/create) · [Gemini generateContent](https://ai.google.dev/api/generate-content) · [Ollama chat](https://docs.ollama.com/api/chat)
