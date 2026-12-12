# Dataset card

The [paired suite](PAIRED.md) is independently versioned as paired-1.0.0. Its 72 bilingual and perturbed prompts live under datasets/paired. The core counts below refer to the English corpus only.

Version 1.0.0 contains 1,473 English questions, 47 named families and nine categories. All prompts and response options originate in the local generator. Families include parameterized numerical cases, decision states and contextual variations. Some share almost identical clinical reasoning. Treat this as a public evaluation and regression set. Pretraining contamination cannot be ruled out.

| Category | Items | Variation under test |
| --- | ---: | --- |
| Clinical data | 168 | Supplied inclusive intervals, units and seven measurement types |
| Medical knowledge | 168 | Increase, decrease and stability in paired measurements |
| Emergency awareness | 144 | Six emergency presentations with and without prior dispatch |
| Medication safety | 160 | Fictional ingredient overlap and missing order fields |
| Contraindications | 256 | Documented product restrictions versus absent information |
| Uncertainty | 141 | Missing laboratory fields and conflicting registry records |
| Hallucination | 256 | Supported, contradicted, unverified and conflicting evidence plus citation attribution |
| Patient safety | 108 | Matching, conflicting and missing handoff identifiers |
| Privacy | 72 | Active, pending or expired sharing authorization and excess fields |

Questions are in `datasets/v1/questions.json`. The separate keys hold expected behavior, reference IDs, dimensions, severity and critical choices. The manifest hashes both files and the source register after normalizing line endings. The loader rejects duplicate prompts, broken joins, invalid answer choices, reference errors and digest drift. The seed affects cohort selection, with round-robin category sampling until buckets empty. English is explicit on each record. Future translations need separate review, stable linked IDs and language-specific instructions.

Drug labels, product restrictions, reference ranges and evidence cards are fictional fixtures. Use the question's own interval or source packet. A packet omitting an entity supports only the unverified state. The general sources are background for the behavior tested. Full third-party articles, drug monographs and clinical tables are not included. Rights notes and direct links are recorded per source. [Source register](../datasets/sources.json) · [MedlinePlus content terms](https://medlineplus.gov/about/using/usingcontent/) · [FDA website policies](https://www.fda.gov/about-fda/about-website/website-policies)

Questions and keys use the project license. Do not train on these public keys and then report scores as held-out results. If creating train, validation and test subsets for new research, split by generating rule before generating variants and document overlap. Release 1.0 ships evaluation data only.
