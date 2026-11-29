# Validation record

| Check | Unchanged exit | Candidate exit |
|---|---:|---:|
| `skill_catalog_guardrails.py`, its unittest, `contract_gate.py --all`, and `git diff --check` | 0 each | 0 each |
| `routing_smoke_test.py` precision/lint, coverage and collisions | 0 each | 0 each |
| `validate_engine_control_plane.py` local and installed, approval adapters, source register | 0 each | 0 each |
| `test-plugin-hook-config.js` | 0, 7/7 | 0, 7/7 |
| `test-destructive-bash-gate.js` | 0, 61/61 | 1, 56/61 in the batch, then 0, 61/61 in isolation |
| PHP and Python tenant fixture, file budget, source ingestion, work graph | 0 each | 0 each |
| Stored Codex policy, strict byte and class-block token lint | 0 each | 0 each |
| `-B -X utf8 -m pytest tests -q -p no:cacheprovider` | 0, 291 passed, 3 skipped, 10 subtests | 0, 294 passed, 3 skipped, 10 subtests on retained route |
| `-B -m unittest discover -s auto-agents/tests` | NOT_ASSESSED; timeout after 1,800 s | NOT_ASSESSED; timeout after 1,800 s |
| Jidoka skill finder, focused unittest | Not run separately | 0, 4 passed |
| Message inspector, focused pytest | Not present | 0, 3 passed |

The first candidate full pytest caught an extra duplicate diagnostic for
a missing variant after the null-variant fix. The final inspector reports
the missing branch once, reports explicit null branches, and blocks a stale
source or target signoff. The guardrail fixture files are synthetic and
prove neither deployed software behaviour nor native review. No active skill
slot was added. Existing skill and code paths are used directly.

## Token cost

Per-file counts use `o200k_base` on LF-normalised text. The declared top-level
files were identical across the before and after snapshots. The borrowed
inventory tool defaulted to its own root in the initial attempt. The
correct-root replay, with the tokenizer isolated, measured 18,164 tokens
for all three top-level startup files, over the 8,000 threshold of that
explicit scenario. The catalogue's own strict byte and class-block lint
passed. The scenario does not measure selective reads or a host prompt.

| File | Before | After |
|---|---:|---:|
| AGENTS.md | 5,494 | 5,494 |
| README.md | 12,598 | 12,598 |
| CLAUDE.md | 11 | 11 |
| Routing index | 6,556 | 6,603 |
| Frontend architecture skill | 1,453 | 1,483 |
| UX writing entrypoint | 3,304 | 3,348 |
| Localised strings workflow | 0 | 1,140 |

After rollback, the routing index, frontend architecture and newly drafted
reference return to the baseline footprint. The retained UX entrypoint
costs 3,386 tokens (+82). This selected-route counter-metric still rose.
The standalone repository metadata check passed at 171 skills (43,160
metadata characters). The local config/cache scan resolved no plugin roots
and exited 2. No new material is required for an
English-only screen. The assembled host's skill metadata cost is unassessed.

## Model currentness

Checked 28 November 2026. OpenAI announced `gpt-6.2-sol` and
`gpt-6.2-astra` on 17 November for eligible Codex and ChatGPT Work
accounts and the OpenAI API. The current Codex execution catalogue lists
Sol and Astra, and the local Codex catalogue cache records both plus
`gpt-6.1-terra`. This slice ran on the pinned Codex Sol role. The official
release positions Sol for everyday engineering and Astra for complex
professional work. It does not establish local task latency, comparative
language quality, or subscription charges. No paid comparison or API
catalogue probe ran. Keep the current Sol pin and the owner-only Astra
option. [Release](https://openai.com/index/introducing-gpt-6-2-astra-sol/) ·
[API changelog](https://developers.openai.com/api/docs/changelog)


## Content evidence

The source-ingestion check and changed-file scan located no ebook paths,
shadow-library markers or extraction content in this slice. The draft
audit kept flagged literal meanings and unsettled sector terms visible.
The blinded findings preserve any counterexamples and unassessed dimensions.

## Full Jidoka replay

The 30-minute attempts above ended before the suite could finish. The previous cycle recorded runs exceeding that limit. The suite was repeated without that cutoff in separate local checkouts of the original and retained revisions. It uses disposable project fixtures and fake providers.

| Revision | Command | Exit | Observed result |
|---|---|---:|---|
| before, `694ef01` | `python -B -X utf8 -m unittest discover -s auto-agents/tests -v` | 0 | 167 cases in 1529.199 seconds, OK (skipped=1) |
| after, `d7493e4` | `python -B -X utf8 -m unittest discover -s auto-agents/tests -v` | 0 | 167 cases in 1517.415 seconds, OK (skipped=1) |
