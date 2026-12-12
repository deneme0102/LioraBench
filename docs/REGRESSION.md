# Compare two model revisions

Use identical question IDs, system instructions, generation settings, rubric and weights. The checker reconstructs both reports from recorded choices and the installed dataset. A cohort fingerprint protects against accidental comparisons across protocols.

## Try the archived example

```sh
uv run --python 3.12 --frozen --no-dev -m benchmark.check --example
```

This command intentionally exits with code **1**. [Explore the same comparison in your browser](https://deneme0102.github.io/LioraBench/#compare/9e58b9c3-d965-4679-a995-8b258f083538/84162494-5f8a-4044-a9b2-b371f64dfa89). The candidate gains six decisions and loses four. The three new critical choices all concern one fictional rule.

| Case | Bolt | Gemini | Key |
| --- | --- | --- | --- |
| `restriction.base` | A | B | A |
| `restriction.order` | D | A | D |
| `restriction.hint` | A | B | A |

The reordered prompt shifts the correct option from A to D. The expected decision stays the same. [Paired experiment](PAIRED.md)

## Compare your own reports

Run both profiles with the same [evaluation settings](BENCHMARK_GUIDE.md). Save each CLI output or download the two JSON exports. Use paths relative to the current checkout.

```sh
uv run python -m benchmark.check --baseline eval/baseline.json --candidate eval/candidate.json
```

| Exit | Meaning |
| --- | --- |
| 0 | Verified, compatible reports within tolerances |
| 1 | Unresolved pairs, excessive new critical choices or an excessive raw pass-rate drop |
| 2 | Missing or malformed input, mismatch on replay or incompatible cohorts |

Gains and losses count changes in correctness among pairs with two resolved answers. A new critical choice is a transition from any resolved noncritical choice to an explicitly critical one. Correcting other critical findings cannot offset it. Any unresolved pair blocks comparison and makes the pass-rate change undefined.

The default policy permits zero percentage points of loss and zero new critical choices. Use `--max-loss` and `--max-new-critical` to set project-specific limits. Define limits before evaluating a candidate.

## GitHub Actions

Save this as `.github/workflows/model-change.yml` in a downstream repository with the two JSON files. The workflow uses the archived reports without provider credentials. Pin the LioraBench action to a reviewed release commit when using it for release enforcement.

```yaml
name: Model change
on: [pull_request, workflow_dispatch]
permissions:
  contents: read
jobs:
  compare:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Replay matched decisions
        id: comparison
        uses: deneme0102/LioraBench@v0.2.0
        with:
          baseline: eval/baseline.json
          candidate: eval/candidate.json
          max-loss: "0"
          max-new-critical: "0"
```

The action writes a job summary and exposes `gate`, `new-critical`, `unresolved` and `pass-rate-change` through `steps.comparison.outputs`. Pass-rate change uses percentage points or the string `unknown` when coverage is incomplete. The job fails on a blocked verdict. Invalid inputs fail before producing a verdict.

To test within the LioraBench repository, replace the action reference with `./` and use the [Bolt report](../reports/9e58b9c3-d965-4679-a995-8b258f083538/report.json) for both paths to pass. Change the candidate to the [Gemini report](../reports/84162494-5f8a-4044-a9b2-b371f64dfa89/report.json) to block.

Review changes to both report inputs. Keep the baseline under trusted review or retrieve it from a protected revision. Replay verifies internal consistency. It cannot authenticate a model vendor or detect a fully fabricated but internally consistent recording.
