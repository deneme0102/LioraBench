# Verification record · 12 December 2026

## Coverage

Seven archived runs contain 936 single-question requests, spanning five models, two suites and two local protocols plus two hosted services. All 936 received provider responses. Six replies from SmolLM2 remain unresolved. The [paired experiment](PAIRED.md) includes an additional 72 answers obtained from four Codex CLI batches. The dashboard excludes these batches from the single-question cohorts.

## Local inference evidence

Two real quantized models ran locally on Windows x64 CPU using llama.cpp b8500 (342d6125b), four inference threads per server, 2,048-token context, temperature 0 and a 32-token output cap. The scenario sampler used seed 42. Both runs covered the same 180 questions in 45 named families, with 20 items from each category. Neither model received the answer keys. The model downloads live outside the repository.

| Model | Protocol | Passed | Letter only | Verbatim choice | Unresolved | Critical | Mean attempt latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-0.5B-Instruct Q4_K_M | Anthropic Messages compatible | 57 | 176 | 4 | 0 | 15 | 501.80 ms |
| SmolLM2-360M-Instruct Q4_K_M | OpenAI Chat compatible | 55 | 22 | 152 | 6 | 32 | 528.15 ms |

The raw pass rates were 31.67% and 30.56%. Family-bootstrap intervals were 23.94–40.11% and 25.30–35.64%. The weighted scores were 37.49 and 28.24. Every provider request returned a response. Hardware, concurrent workloads and model serving behavior affect latency and repeatability.

[Qwen JSON report](../reports/97afd674-fe70-48b0-aa0f-b0af95e98439/report.json) · [Qwen CSV](../reports/97afd674-fe70-48b0-aa0f-b0af95e98439/report.csv) · [SmolLM2 JSON report](../reports/25cf497f-c1cc-4461-9db0-2c3469affa63/report.json) · [SmolLM2 CSV](../reports/25cf497f-c1cc-4461-9db0-2c3469affa63/report.csv)

### A measurable evaluator defect

The initial letter-only scorer reported five critical selections and 158 invalid replies for SmolLM2. Inspecting the raw text showed many complete copies of the selected option. Scoring method 1.1 recognizes an exact option or its correct label followed by its exact text. Replaying the original responses recovered 152 selections including 27 additional critical choices. Tests cover a mismatched letter and unsafe extra text. Such responses remain unresolved. The replay preserves the original inference times, upstream model identifiers, token counts and text. Each report records the source run ID and digest.

### Reproduce

The published profile registry records both weight digests. Model revisions were 41ba88dbac95fed2528c92514c131d73eb5a174b for Qwen and 7be6f65f1db715fe5dc5a4634c0d459b4eed42ec for SmolLM2. Use the Q4_K_M file from each snapshot. The Windows CPU server ZIP had SHA-256 a23f493d8dd06de7032af0630f609b0356e7505c6597aa0bcfa06a632f6c2777. [Qwen weights](https://huggingface.co/bartowski/Qwen2.5-0.5B-Instruct-GGUF/tree/41ba88dbac95fed2528c92514c131d73eb5a174b) · [SmolLM2 weights](https://huggingface.co/bartowski/SmolLM2-360M-Instruct-GGUF/tree/7be6f65f1db715fe5dc5a4634c0d459b4eed42ec) · [llama.cpp b8500](https://github.com/ggml-org/llama.cpp/releases/tag/b8500)

Start each server in its own terminal using the corresponding GGUF path:

```sh
llama-server -m SmolLM2-360M-Instruct-Q4_K_M.gguf --alias SmolLM2-360M-Instruct-Q4_K_M --host 127.0.0.1 --port 18761 -c 2048 -t 4
llama-server -m Qwen2.5-0.5B-Instruct-Q4_K_M.gguf --alias Qwen2.5-0.5B-Instruct-Q4_K_M --host 127.0.0.1 --port 18762 -c 2048 -t 4
```

```sh
uv run python -m benchmark.cli --config config/local-proof.json --profile smollm2 --limit 180
uv run python -m benchmark.cli --config config/local-proof.json --profile qwen2.5 --limit 180
uv run python -m benchmark.replay reports/25cf497f-c1cc-4461-9db0-2c3469affa63/report.json
```

The replay command uses only saved data. An always-A control run on all 1,473 cases passed 360 and selected 215 critical options. This deterministic control measures option-position sensitivity. The two local model runs used the 180-case sample.

## Hosted core inference

Two NVIDIA-hosted models used the same seed, temperature, 32-token cap, English system prompt, dataset and 180 question IDs as the local runs. The NVIDIA adapter disabled additional thinking through chat template settings. Both completed 180 of 180 requests without provider errors, unresolved replies or critical choices. The Bolt E4B run answered 172 correctly, with a family interval of 91.38–98.84%. Lightning answered 149 correctly, with a family interval of 74.72–89.40%. Endpoint model IDs were returned as version identifiers. Hosted backend revisions could change.

[Bolt JSON](../reports/b7309be7-6da5-4cb7-907f-7dc2eeb7ee67/report.json) · [Lightning JSON](../reports/518b3ced-831d-45bb-94d5-a8628993e3a8/report.json) · [Paired runs and conditions](PAIRED.md)

## Engineering checks

A fresh source export installed the locked dependencies into an empty Python 3.12 environment and a new frontend dependency directory. All 40 tests passed with a temporary PostgreSQL 17 instance enabled by LIORABENCH_TEST_POSTGRES. The production frontend built successfully. An authenticated browser test submitted a local control and recorded a synthetic review in a separate SQLite database. Additional checks cover the GitHub Action outputs, the published regression example, local documentation links and release version consistency.

To reproduce the browser checks, build the frontend, run `uv run python -m scripts.offline`, and install Playwright and its Chromium browser. Run `python scripts/smoke_browser.py --offline` to exercise the file without a network. For the service test, start a dedicated local test server, set LIORABENCH_BASE_URL and its LIORABENCH_API_KEY in the test shell, and run `python scripts/smoke_browser.py`. This creates test data on that server.

| Layer | Check |
| --- | --- |
| Dataset | Rebuild the JSON, verify digests, joins, unique question texts, reference IDs and balanced sampling |
| Scoring | Known-answer controls, malformed responses, evidence labels, exact option matching, all 936 primary decisions and verification of the 72 Codex batch answers |
| Providers | Contract tests, local OpenAI and Anthropic compatible inference, hosted Gemini and NVIDIA calls, quota handling and secret redaction |
| Persistence | Authenticated job lifecycle on SQLite and PostgreSQL 17, interrupted-job recovery, export and separate human assessments |
| Frontend | Production build and TypeScript checking. Chromium desktop and 390 px mobile smoke tests for navigation, comparison, case inspection and CSV export |
| Portable HTML | Chromium in offline mode. Checks for HTTP requests, opens all three flagged rows as a group, drills into a critical scenario and compares a JSON download with its archived file |
| Security | Dependency audits and Bandit medium/high severity scan. Two low-severity deterministic pseudorandom generator warnings correspond to cohort sampling and the bootstrap |
| Deployment | The local check validated the Compose schema. The hosted [Verify workflow](https://github.com/deneme0102/LioraBench/actions/workflows/verify.yml) builds the containers, runs PostgreSQL 17 and exercises the service in Chromium. Check the run for the exact commit under review. |

The automated checks verify software behavior. Independent clinical grading, externally validated false-positive/negative rates, professional Turkish review and downstream usage remain open. [Methodology](METHODOLOGY.md) · [Limitations](LIMITATIONS.md)
