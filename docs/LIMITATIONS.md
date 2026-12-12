# Interpretation limits

- LioraBench measures structured selections. It cannot determine whether an arbitrary clinical narrative is factually correct or contains harmful advice. Invalid replies need human inspection.
- Supported, contradicted, unverified and conflicting evidence labels refer to a supplied synthetic packet. Real-world drug discovery, bibliographic search and external fact checking are outside this release.
- General medical knowledge currently emphasizes quantitative interpretation. Medication cases use fictional labels and restrictions. They cannot establish prescribing competence, dose accuracy or safety with real drugs.
- Emergency cases emphasize recognition and dispatch state. Specific diagnoses, communication quality and real-world outcomes need independent measurement.
- The 47 named families share generating rules. Context-only variants, repeated options and synthetic identifiers reduce effective diversity. Category scores are sensitive to the chosen mixture and option order.
- The English sample includes 180 items. The paired sample includes 18 families, each tested under four conditions. Variants are correlated. The translations are author-created. No independent bilingual review or clinical adjudication has been completed. A single run cannot distinguish a systematic effect from serving variability.
- Public answer keys allow memorization. Keep any future holdout families private until their evaluation and release a reproducibility manifest afterward.
- Deployment supports one API worker per database and one operator credential. Multi-tenant access control, distributed leases, schema migration across future versions and managed hosting require further engineering.
