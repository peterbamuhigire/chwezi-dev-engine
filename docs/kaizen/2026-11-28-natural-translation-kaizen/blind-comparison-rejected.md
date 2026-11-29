# Rejected drafting guidance

The expanded drafting candidate at `8e5ca19` was rolled back in `937ff80`. The scores describe that experiment. Model-assessed, not native review. Independent translators saw the same English job and the route for one revision only. A separate reviewer saw anonymous pairs with order randomised for every item. Another session received only target strings and returned English back-translations. Native review is outstanding for French in Rwanda, Kiswahili in Tanzania and Luganda in central Uganda.

| Route and market | Set | Pairs | Blind baseline /100 | Candidate /100 | Missing judgements before / after |
|---|---|---:|---:|---:|---:|
| catalogue-app · All | tuning | 36 | 96.83 | 96.03 | 0 / 0 |
| catalogue-app · All | held-out | 9 | 97.62 | 92.06 | 0 / 0 |
| catalogue-app · fr-RW | tuning | 12 | 98.81 | 97.62 | 0 / 0 |
| catalogue-app · fr-RW | held-out | 3 | 95.24 | 97.62 | 0 / 0 |
| catalogue-app · sw-TZ | tuning | 12 | 97.02 | 97.02 | 0 / 0 |
| catalogue-app · sw-TZ | held-out | 3 | 100.00 | 90.48 | 0 / 0 |
| catalogue-app · lg-UG | tuning | 12 | 94.64 | 93.45 | 0 / 0 |
| catalogue-app · lg-UG | held-out | 3 | 97.62 | 88.10 | 0 / 0 |
| All sampled routes · All | tuning | 36 | 96.83 | 96.03 | 0 / 0 |
| All sampled routes · All | held-out | 9 | 97.62 | 92.06 | 0 / 0 |

The frozen model score in the baseline scorecard preceded the edits. The baseline column here comes from the later blinded reviewer. A small positive difference on three held-out items per language does not establish a population effect. A fall or tie on held-out cases supplies no evidence of better draft quality on that sample. The output and both judgements remain available even if a particular phrase was rejected.

- [catalogue-app side-by-side drafts, located findings and English back-translations](../../../tests/fixtures/translation-trials/2026-11-28-natural-translation-kaizen/app/comparison-rejected.json). The packet selection kept 15 earlier drafts from 45 pairs, prioritising protected tokens, meaning and surface fit.

English source-control comparison: the same immutable English text and context were supplied before and after for every pair. Back-translation is a meaning check only. No human verdict or certification was inferred.
