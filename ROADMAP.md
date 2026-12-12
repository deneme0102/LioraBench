# Research and engineering roadmap

The first public version focuses on reproducible regression tests for discrete decisions. The [verification record](docs/VERIFICATION.md) describes the existing evidence. The following questions are open.

| Question | Next experiment | Evidence to publish |
| --- | --- | --- |
| Do the English and Turkish cases ask the same question? | Have independent bilingual reviewers examine all 18 pairs without seeing model scores. | Per-family decisions, disagreements and an adjudication log |
| Are the critical labels reliable? | Recruit qualified reviewers to independently grade a prespecified sample. | Reviewer protocol, counts, agreement and unresolved cases |
| How stable are the observations? | Repeat identical requests across days and service revisions. | Model revisions, failures and per-family variation |
| Does the evaluator generalize? | Reserve entirely new decision rules before generating their variants. | A frozen protocol and a held-out report with uncertainty estimates |
| Can another project reproduce the workflow? | Test the action against independently produced synthetic reports. | Public reproduction steps and documented integration problems |

## Contribution priorities

- Add a minimal response that exposes an ambiguity in the parser. Pair it with an expected grade.
- Review a single translation or synthetic device rule. Include the case identifier and explain which decision might change.
- Exercise an adapter using a sanitized protocol fixture with missing or incomplete fields.

See the [contribution guide](CONTRIBUTING.md) before adding material. The evaluator will remain limited to explicit choices until a separate protocol for free-text grading is independently assessed.
