# Experiment log

- The candidate linked the existing `ux-writing` entry and frontend
  architecture to more detailed drafting guidance. No active skill slot was added. The example checks a
  flat message record with complete variants, a named-slot signature and a
  review receipt for each exact variant.
- The fixture exercises preview and fails when release runs on the draft.
  Testing with synthetic signers distinguishes supplied receipts from stale
  bytes, altered placeholders and a missing French branch. A null variant
  could have passed the first implementation's check. The revised validator
  diagnoses a missing variant and the negative test reproduces it.
- Removed an initial top-level README expansion after measuring startup cost.
  Workflows live in the specific owner and routing index.
- **Rollback.** Blinded tuning and held-out both declined. Commit `937ff80`
  withdrew the candidate prose and routing links. The retained entry links
  the draft fixture and exact-version checks. The tested candidate remains
  recoverable from `8e5ca19` and its [rejected comparison](blind-comparison-rejected.md).
- **Retained route check.** Six route fingerprints matched the final route
  used by the independent translator. Tuning and held-out pooled scores
  still declined. The [final comparison](blind-comparison.md) describes
  the shipped mechanics-only route. Keep the demo checks for their
  independently observed release control.
