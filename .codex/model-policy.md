## Codex model and delegation policy

Peter's rule, effective 2026-12-12. Apply only in Codex. This overrides
generic model-class routing. Other hosts retain their models and domain gates.

- Default root, review and execution roles to `gpt-6.3-astra` with medium
  reasoning unless the owner selected a different model or effort. Preserve
  explicit selections and running sessions. Apply the default to new sessions.
- Check the active host and account catalogue. If Astra 6.3 is unavailable,
  use the approved `gpt-6.1-terra`/medium fallback when available and report it.
  If neither is available, report the limitation without guessing a substitute
  or weakening acceptance checks.
- Before spawning, check the actual delegation catalogue and role constraints,
  which can differ from the CLI catalogue. Pin each new role to the available
  approved model and reasoning level. If overrides require a no-history fork,
  provide a sufficient bounded brief. Preserve the selected model through
  nested execution. This policy does not itself authorise delegation.
- Give each worker its outcome, context, exact scope, file ownership,
  constraints, acceptance checks and evidence handoff. Parallel writers need
  independent ownership. Keep trivial tasks with the root.
- Disclose missing files, unavailable tools/models, failed calls and other
  blockers promptly, with the affected outcome and next viable step. Record
  worker failures, inspect the cause and narrow or retry safely. Never imply
  delegation, verification or completion without observed evidence.
- Before final delivery, the assigned model reviews the real diff and relevant
  tests, resolves material findings and conflicts, and waits for required
  agents. Missing tests, sources or reviewers remain `NOT_ASSESSED`.
- Every Kaizen checks current official releases AND the active runtime/account
  catalogue. Record dated URLs, model IDs, availability by surface, task fit,
  cost/latency/quality evidence and uncertainty, and a retain/change decision.
  Use the retained research currentness workflow. Vendor benchmarks and API
  token prices do not establish local task savings or subscription charges.
- Keep stable prompt prefixes unchanged where the host supports it; append
  new instructions and task updates. Never let cache optimisation override
  current user instructions, compaction needs, privacy or correctness.
- These defaults remain until Peter authorises a verified replacement. Recheck
  on a release, catalogue or host change. Missing evidence stays `NOT_ASSESSED`.
  Preserve permissions, billing mode, tools, data boundaries and domain gates;
  no model update authorises publishing or administrative changes.

On 12 December 2026 the [OpenAI Codex availability guidance](https://help.openai.com/en/articles/12003714-chatgpt-business-models-and-limits)
and the local CLI and delegation catalogues were checked. Verify availability
again on the actual execution surface.
